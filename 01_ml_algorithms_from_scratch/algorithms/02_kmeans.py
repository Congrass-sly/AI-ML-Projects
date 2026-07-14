"""2. K-means 聚类算法 — 手写实现"""
import numpy as np

class KMeans:
    def __init__(self, n_clusters=3, max_iters=100, tol=1e-4):
        self.n_clusters = n_clusters
        self.max_iters = max_iters
        self.tol = tol

    def fit_predict(self, X):
        n = len(X)
        # K-means++ init
        centers = [X[np.random.randint(n)]]
        for _ in range(1, self.n_clusters):
            dists = np.min([np.sum((X-c)**2, axis=1) for c in centers], axis=0)
            probs = dists / dists.sum()
            centers.append(X[np.random.choice(n, p=probs)])
        centers = np.array(centers)

        for it in range(self.max_iters):
            # Assign
            labels = np.argmin(np.array(
                [np.sum((X-c)**2, axis=1) for c in centers]), axis=0)
            # Update
            new_centers = np.array([X[labels==k].mean(axis=0)
                                    for k in range(self.n_clusters)])
            if np.sum((new_centers-centers)**2) < self.tol:
                break
            centers = new_centers
        return labels

if __name__ == '__main__':
    np.random.seed(42)
    X = np.vstack([np.random.randn(30,2)+[0,0],
                   np.random.randn(30,2)+[5,5],
                   np.random.randn(30,2)+[0,5]])
    km = KMeans(n_clusters=3)
    labels = km.fit_predict(X)
    print(f'KMeans: {len(set(labels))} clusters, sizes={np.bincount(labels)}')
