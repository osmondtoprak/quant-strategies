"""Research copy of the Appendix A parser. See protocol.md for operator conventions."""

import math
import re
from numpy.lib.stride_tricks import sliding_window_view

import numpy as np
import pandas as pd

from _formulas import FORMULAS

class Skip(Exception):
    pass


# ---------------------------------------------------------------- operators (Appendix A.2)
def _d(d):
    return int(math.floor(float(d)))


def _isna(x):
    return x.isna() if isinstance(x, pd.DataFrame) else False


def _clean(df):
    return df.replace([np.inf, -np.inf], np.nan) if isinstance(df, pd.DataFrame) else df


def _cmp(a, b, fn):
    res = fn(a, b).astype(float)
    bad = _isna(a) | _isna(b)
    return res.where(~bad) if isinstance(bad, pd.DataFrame) else res


def lt(a, b): return _cmp(a, b, lambda x, y: x < y)
def gt(a, b): return _cmp(a, b, lambda x, y: x > y)
def le(a, b): return _cmp(a, b, lambda x, y: x <= y)
def ge(a, b): return _cmp(a, b, lambda x, y: x >= y)
def eq(a, b): return _cmp(a, b, lambda x, y: x == y)
def or_(a, b): return _cmp(a, b, lambda x, y: (x != 0) | (y != 0))
def and_(a, b): return _cmp(a, b, lambda x, y: (x != 0) & (y != 0))


def where_(c, a, b):
    A = a.values if isinstance(a, pd.DataFrame) else a
    B = b.values if isinstance(b, pd.DataFrame) else b
    out = pd.DataFrame(np.where(c.values != 0, A, B), index=c.index, columns=c.columns)
    return out.where(~c.isna())


def pow_(a, b):
    return _clean(a ** b)


def div_(a, b):
    return _clean(a / b)


def _abs(x): return x.abs()
def _log(x): return np.log(x.where(x > 0)) if isinstance(x, pd.DataFrame) else math.log(x)
def _sign(x): return np.sign(x)
def rank(x): return x.rank(axis=1, pct=True)
def delay(x, d): return x.shift(_d(d))
def delta(x, d): return x - x.shift(_d(d))
def correlation(x, y, d):
    # Compute from centered windows. Restrict the temporary working set for long horizons.
    n=_d(d)
    a,b=x.to_numpy(),y.to_numpy()
    out=np.full(a.shape,np.nan)
    if len(a)>=n:
        xw=sliding_window_view(a,n,axis=0)
        yw=sliding_window_view(b,n,axis=0)
        step=max(1,1000000//(a.shape[1]*n))
        for j in range(0,len(xw),step):
            u,v=xw[j:j+step],yw[j:j+step]
            zero=(np.ptp(u,axis=2)==0)|(np.ptp(v,axis=2)==0)
            u=u-u.mean(2,keepdims=True)
            v=v-v.mean(2,keepdims=True)
            den=np.sqrt(np.einsum('ijk,ijk->ij',u,u)*np.einsum('ijk,ijk->ij',v,v))
            with np.errstate(divide='ignore',invalid='ignore'):
                piece=np.einsum('ijk,ijk->ij',u,v)/den
            piece[zero&np.isfinite(den)]=0
            out[j+n-1:j+n-1+len(u)]=piece.clip(-1,1)
    return pd.DataFrame(out,index=x.index,columns=x.columns)


def covariance(x, y, d): return x.rolling(_d(d)).cov(y)
def scale(x, a=1.0): return _clean(x.div(x.abs().sum(axis=1), axis=0) * a)
def signedpower(x, a): return np.sign(x) * x.abs() ** a
def ts_min(x, d): return x.rolling(_d(d)).min()
def ts_max(x, d): return x.rolling(_d(d)).max()
def _sum(x, d): return x.rolling(_d(d)).sum()
def stddev(x, d): return x.rolling(_d(d)).std()
def product(x, d): return _ts_apply(x,d,lambda w,k: np.prod(w,axis=-1))


def decay_linear(x, d):
    d = _d(d)
    acc = sum((d - k) * x.shift(k) for k in range(d))
    return acc / (d * (d + 1) / 2)


def _windows(x, d):
    a = x.values.astype(float)
    T, N = a.shape
    if T < d:
        return None, a
    return sliding_window_view(a, d, axis=0), a  # (T-d+1, N, d)


def _ts_apply(x, d, fn):
    d = _d(d)
    w, a = _windows(x, d)
    out = np.full(a.shape, np.nan)
    if w is not None:
        step=max(1,1000000//(d*a.shape[1]))
        for j in range(0,len(w),step):
            tile=w[j:j+step]
            r=fn(tile,d).astype(float)
            r[np.isnan(tile).any(-1)]=np.nan
            out[j+d-1:j+d-1+len(tile)]=r
    return pd.DataFrame(out, index=x.index, columns=x.columns)


def ts_rank(x, d):
    def f(w, d):
        last = w[..., -1:]
        return ((w < last).sum(-1) + ((w == last).sum(-1) + 1) / 2) / d
    return _ts_apply(x, d, f)


def ts_argmax(x, d): return _ts_apply(x, d, lambda w, d: np.argmax(np.nan_to_num(w, nan=-np.inf), axis=-1) + 1)
def ts_argmin(x, d): return _ts_apply(x, d, lambda w, d: np.argmin(np.nan_to_num(w, nan=np.inf), axis=-1) + 1)


def _min(x, y):
    if isinstance(y, (int, float)):
        return ts_min(x, y)
    return pd.DataFrame(np.minimum(x.values, y.values), index=x.index, columns=x.columns)


def _max(x, y):
    if isinstance(y, (int, float)):
        return ts_max(x, y)
    return pd.DataFrame(np.maximum(x.values, y.values), index=x.index, columns=x.columns)


def indneutralize(x, g):
    labels=g.reindex(x.columns)
    if labels.isna().any():
        raise ValueError("incomplete group map")
    return x-x.T.groupby(labels,sort=False).transform('mean').T


FUNCS = {"abs": _abs, "log": _log, "sign": _sign, "rank": rank, "delay": delay, "delta": delta,
         "correlation": correlation, "covariance": covariance, "scale": scale, "signedpower": signedpower,
         "decay_linear": decay_linear, "indneutralize": indneutralize, "ts_min": ts_min, "ts_max": ts_max,
         "ts_argmax": ts_argmax, "ts_argmin": ts_argmin, "ts_rank": ts_rank, "min": _min, "max": _max,
         "sum": _sum, "product": product, "stddev": stddev}
OPS = dict(lt=lt, gt=gt, le=le, ge=ge, eq=eq, or_=or_, and_=and_, where_=where_, pow_=pow_, div_=div_)

# ---------------------------------------------------------------- parser: paper syntax -> python code
TOKEN = re.compile(r"\s*(?:(\d*\.\d+|\d+\.?)|([a-z_][a-z_0-9.]*)|(\|\||&&|==|<=|>=|[()?:,<>+\-*/^]))")


def tokenize(s):
    s, pos, out = s.lower(), 0, []
    while pos < len(s):
        if s[pos:].strip() == "":
            break
        m = TOKEN.match(s, pos)
        if not m:
            raise ValueError(f"cannot tokenize at: {s[pos:pos + 20]}")
        pos = m.end()
        out.append(("num", m.group(1)) if m.group(1) else ("id", m.group(2)) if m.group(2) else ("op", m.group(3)))
    return out


class Parser:
    def __init__(self, toks):
        self.t, self.i, self.names = toks, 0, set()

    def peek(self): return self.t[self.i] if self.i < len(self.t) else (None, None)

    def eat(self, v=None):
        k, x = self.peek()
        if v is not None and x != v:
            raise ValueError(f"expected {v}, got {x}")
        self.i += 1
        return x

    def expr(self):
        c = self.or_()
        if self.peek()[1] == "?":
            self.eat("?")
            a = self.expr()
            self.eat(":")
            b = self.expr()
            return f"where_({c}, {a}, {b})"
        return c

    def or_(self):
        a = self.and_()
        while self.peek()[1] == "||":
            self.eat()
            a = f"or_({a}, {self.and_()})"
        return a

    def and_(self):
        a = self.cmp()
        while self.peek()[1] == "&&":
            self.eat()
            a = f"and_({a}, {self.cmp()})"
        return a

    def cmp(self):
        a = self.add()
        names = {"<": "lt", ">": "gt", "<=": "le", ">=": "ge", "==": "eq"}
        while self.peek()[1] in names:
            f = names[self.eat()]
            a = f"{f}({a}, {self.add()})"
        return a

    def add(self):
        a = self.mul()
        while self.peek()[1] in ("+", "-"):
            op = self.eat()
            a = f"({a} {op} {self.mul()})"
        return a

    def mul(self):
        a = self.unary()
        while self.peek()[1] in ("*", "/"):
            op = self.eat()
            b = self.unary()
            a = f"({a} * {b})" if op == "*" else f"div_({a}, {b})"
        return a

    def unary(self):
        if self.peek()[1] == "-":
            self.eat()
            return f"(-{self.unary()})"
        return self.pow()

    def pow(self):
        a = self.atom()
        if self.peek()[1] == "^":
            self.eat()
            return f"pow_({a}, {self.unary()})"
        return a

    def atom(self):
        k, x = self.peek()
        if k == "num":
            self.eat()
            return repr(float(x))
        if k == "id":
            self.eat()
            if self.peek()[1] == "(":
                self.eat("(")
                args = []
                if self.peek()[1] != ")":
                    args.append(self.expr())
                    while self.peek()[1] == ",":
                        self.eat()
                        args.append(self.expr())
                self.eat(")")
                if x not in FUNCS:
                    raise ValueError(f"unknown function {x}")
                return f"F['{x}']({', '.join(args)})"
            self.names.add(x)
            return f"V['{x}']"
        if x == "(":
            self.eat("(")
            e = self.expr()
            self.eat(")")
            return e
        raise ValueError(f"unexpected token {x}")


def compile_alpha(n):
    p = Parser(tokenize(FORMULAS[n]))
    code = p.expr()
    if p.i != len(p.t):
        raise ValueError(f"alpha {n}: trailing tokens")
    return code, p.names


def evaluate(n, data, labels, vwap=None):
    code, names=compile_alpha(n)
    if 'vwap' in names and vwap is None:
        raise Skip('VWAP input unavailable')
    variables={k:data[k] for k in names if k in data}
    for key in names:
        if key.startswith('indclass.'):
            variables[key]=labels[key.split('.')[1]]
        if key=='vwap':
            variables[key]=vwap
        if re.fullmatch(r'adv[0-9]+',key):
            variables[key]=data['dollars'].rolling(int(key[3:])).mean()
    assert not names-set(variables)
    env={'__builtins__':{}, 'F':FUNCS,'V':variables,**OPS}
    with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
        return _clean(eval(code,env))
