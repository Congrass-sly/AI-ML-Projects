"""1. 层次聚类算法 (Hierarchical Clustering) — 手写实现"""
import numpy as np

class HierarchicalClustering:
    def __init__(self, n_clusters=3, linkage='single'):
        self.n_clusters = n_clusters
        self.linkage = linkage

    def _distance_matrix(self, X):
        n = len(X)
        D = np.zeros((n, n))
        for i in range(n):
            D[i] = np.sqrt(np.sum((X - X[i])**2, axis=1))
        return D

    def _cluster_distance(self, D, c1, c2):
        dists = []
        for i in c1:
            for j in c2:
                dists.append(D[i, j])
        if self.linkage == 'single': return np.min(dists)
        elif self.linkage == 'complete': return np.max(dists)
        else: return np.mean(dists)  # average

    def fit_predict(self, X):
        n = len(X)
        D = self._distance_matrix(X)
        clusters = [[i] for i in range(n)]

        while len(clusters) > self.n_clusters:
            # Find closest pair
            min_dist = np.inf; to_merge = (0, 1)
            for i in range(len(clusters)):
                for j in range(i+1, len(clusters)):
                    d = self._cluster_distance(D, clusters[i], clusters[j])
                    if d < min_dist:
                        min_dist = d; to_merge = (i, j)
            # Merge
            i, j = to_merge
            clusters[i].extend(clusters[j])
            del clusters[j]

        labels = np.zeros(n, dtype=int)
        for ci, cluster in enumerate(clusters):
            for idx in cluster:
                labels[idx] = ci
        return labels

if __name__ == '__main__':
    np.random.seed(42)
    X = np.vstack([np.random.randn(30,2)+[0,0],
                   np.random.randn(30,2)+[5,5],
                   np.random.randn(30,2)+[0,5]])
    hc = HierarchicalClustering(n_clusters=3, linkage='average')
    labels = hc.fit_predict(X)
    print(f'Hierarchical Clustering: {len(set(labels))} clusters found')
    print(f'Cluster sizes: {np.bincount(labels)}')
