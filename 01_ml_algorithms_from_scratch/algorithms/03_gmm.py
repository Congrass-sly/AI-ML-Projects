"""3. 高斯混合模型(GMM) — 手写EM算法实现"""
import numpy as np

class GMM:
    def __init__(self, n_components=3, max_iters=100, tol=1e-4):
        self.n = n_components; self.max_iters = max_iters; self.tol = tol

    def _gaussian_pdf(self, X, mean, cov):
        d = len(mean)
        det = np.linalg.det(cov)
        inv = np.linalg.inv(cov)
        diff = X - mean
        return np.exp(-0.5*np.sum(diff@inv*diff, axis=1)) / np.sqrt((2*np.pi)**d*det+1e-10)

    def fit_predict(self, X):
        n, d = X.shape
        # Initialize
        means = X[np.random.choice(n, self.n, replace=False)]
        covs = [np.eye(d)*np.var(X) for _ in range(self.n)]
        pis = np.ones(self.n)/self.n

        for it in range(self.max_iters):
            # E-step: responsibilities
            gamma = np.array([pis[k]*self._gaussian_pdf(X,means[k],covs[k])
                             for k in range(self.n)]).T
            gamma /= gamma.sum(axis=1, keepdims=True)+1e-10
            # M-step
            Nk = gamma.sum(axis=0)
            means = np.array([(gamma[:,k:k+1]*X).sum(axis=0)/Nk[k] for k in range(self.n)])
            covs = [((X-means[k]).T @ ((X-means[k])*gamma[:,k:k+1]))/Nk[k]+np.eye(d)*1e-6
                    for k in range(self.n)]
            pis = Nk/n
        return np.argmax(gamma, axis=1)

if __name__ == '__main__':
    np.random.seed(42)
    X = np.vstack([np.random.randn(30,2)+[0,0],np.random.randn(30,2)+[5,5],np.random.randn(30,2)+[0,5]])
    gmm = GMM(n_components=3)
    labels = gmm.fit_predict(X)
    print(f'GMM: {len(set(labels))} clusters, sizes={np.bincount(labels)}')
