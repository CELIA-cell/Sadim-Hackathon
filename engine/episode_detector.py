"""Regularized detector trained on past simulated episodes, with causal inputs."""
import numpy as np


def design(drivers, early, confirm):
    z = np.nan_to_num(drivers,nan=0.,posinf=0.,neginf=0.).clip(-5,5)
    return np.column_stack([np.ones(len(z)),z,np.abs(z),np.minimum(early,5),
                            np.nan_to_num(confirm,nan=0.).clip(0,5)])


def fit(x, y):
    # All five subjects sampled on a fixed hourly cadence. Each row has equal weight.
    coef=np.zeros(x.shape[1])
    reg=np.eye(len(coef))*12
    reg[0,0]=.01
    for _ in range(25):
        p=1/(1+np.exp(-np.clip(x@coef,-30,30)))
        h=x.T@((p*(1-p))[:,None]*x)+reg
        step=np.linalg.solve(h,x.T@(p-y)+reg@coef)
        coef-=step
        if np.max(abs(step))<1e-6:
            break
    return coef.tolist()


def evidence(x, coef):
    return x@coef
