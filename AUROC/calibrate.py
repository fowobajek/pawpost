"""Positive-slope logistic recalibration. Slope prior prevents separation in auxiliary tasks."""
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize

def one(z,y):
    z=np.asarray(z,dtype='float64');y=np.asarray(y,dtype='float64')
    m=z.mean();sd=max(z.std(),1.e-5);z=(z-m)/sd
    def objective(v):
        a,b=v
        r=z*a+b
        loss=(np.logaddexp(0.,r)-y*r).sum()+.05*a*a
        err=expit(r)-y
        return float(loss),np.array([(err*z).sum()+.1*a,err.sum()])
    fit=minimize(objective,[1.,0.],method='L-BFGS-B',jac=True,bounds=[(.0001,30.),(-30.,30.)],
                 options={'maxiter':200,'ftol':1.e-13,'maxls':50})
    assert fit.success,(fit.message,z.shape)
    a,b=fit.x; assert a>0
    return [float(a/sd),float(b-m*a/sd)]

def fit(z,y):
    return [one(a,b) for a,b in zip(z.T,y.T,strict=True)]

def apply(z,cal,prob=True):
    a,b=np.asarray(cal).T
    values=np.asarray(z,dtype=np.float64)*a+b
    assert np.isfinite(values).all()
    return expit(values.clip(-30,30)) if prob else values
