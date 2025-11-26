import numpy as np

class DummyModel:
    def __init__(self, only_class):
        self.only_class = only_class

    def predict_proba(self, X):
        if self.only_class == 1:
            return np.array([[0.0, 1.0]] * len(X))
        else:
            return np.array([[1.0, 0.0]] * len(X))

