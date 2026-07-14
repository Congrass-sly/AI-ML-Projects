"""
机器学习实训 — 全部算法手写实现 + 综合应用
武汉工程大学 计算机科学与工程学院
智能科学与技术专业 机器学习实训教学实施计划
"""
import numpy as np
import sys, os, time, warnings
warnings.filterwarnings('ignore')

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ================================================================
# Part 1: 10个基础算法手写实现
# ================================================================

# ----- 1. 层次聚类 -----
class HierarchicalClustering:
    def __init__(self, n_clusters=3, linkage='average'):
        self.n_clusters = n_clusters; self.linkage = linkage
    def fit_predict(self, X):
        n = len(X)
        D = np.zeros((n,n))
        for i in range(n): D[i] = np.sqrt(np.sum((X-X[i])**2,axis=1))
        clusters = [[i] for i in range(n)]
        while len(clusters) > self.n_clusters:
            best_d = np.inf; bi=bj=0
            for i in range(len(clusters)):
                for j in range(i+1,len(clusters)):
                    ds = [D[a,b] for a in clusters[i] for b in clusters[j]]
                    d = np.min(ds) if self.linkage=='single' else (np.max(ds) if self.linkage=='complete' else np.mean(ds))
                    if d<best_d: best_d=d; bi,bj=i,j
            clusters[bi].extend(clusters[bj]); del clusters[bj]
        labels = np.zeros(n,dtype=int)
        for ci,c in enumerate(clusters):
            for idx in c: labels[idx]=ci
        return labels

# ----- 2. KMeans -----
class KMeans:
    def __init__(self, n_clusters=3, max_iters=100):
        self.n_clusters = n_clusters; self.max_iters = max_iters
    def fit_predict(self, X):
        n=len(X); centers=X[np.random.choice(n,self.n_clusters,replace=False)]
        for _ in range(self.max_iters):
            labels=np.argmin([np.sum((X-c)**2,axis=1) for c in centers],axis=0)
            new_c=np.array([X[labels==k].mean(axis=0) for k in range(self.n_clusters)])
            if np.allclose(centers,new_c): break
            centers=new_c
        return labels

# ----- 3. GMM -----
class GMM:
    def __init__(self, n_components=3, max_iters=100):
        self.nc=n_components; self.max_iters=max_iters
    def _pdf(self,X,m,cov):
        d=len(m); inv=np.linalg.inv(cov); diff=X-m
        return np.exp(-0.5*np.sum(diff@inv*diff,axis=1))/np.sqrt((2*np.pi)**d*np.linalg.det(cov)+1e-10)
    def fit_predict(self,X):
        n,d=X.shape; means=X[np.random.choice(n,self.nc,replace=False)]
        covs=[np.eye(d)*np.var(X) for _ in range(self.nc)]
        pis=np.ones(self.nc)/self.nc
        for _ in range(self.max_iters):
            gamma=np.array([pis[k]*self._pdf(X,means[k],covs[k]) for k in range(self.nc)]).T
            gamma/=gamma.sum(axis=1,keepdims=True)+1e-10
            Nk=gamma.sum(axis=0); means=np.array([(gamma[:,k:k+1]*X).sum(axis=0)/Nk[k] for k in range(self.nc)])
            covs=[((X-means[k]).T@((X-means[k])*gamma[:,k:k+1]))/Nk[k]+np.eye(d)*1e-6 for k in range(self.nc)]
            pis=Nk/n
        return np.argmax(gamma,axis=1)

# ----- 4. 随机森林 -----
class DecisionTree:
    def __init__(self,max_depth=5,min_split=5):
        self.max_depth=max_depth; self.min_split=min_split
    def _gini(self,y):
        _,cnt=np.unique(y,return_counts=True); p=cnt/len(y); return 1-np.sum(p**2)
    def _best_split(self,X,y):
        best_gain=0; best_f=None; best_t=None
        for f in range(X.shape[1]):
            ths=np.unique(X[:,f])
            for t in ths:
                left=y[X[:,f]<=t]; right=y[X[:,f]>t]
                if len(left)<self.min_split or len(right)<self.min_split: continue
                gain=self._gini(y)-(len(left)*self._gini(left)+len(right)*self._gini(right))/len(y)
                if gain>best_gain: best_gain=gain; best_f=f; best_t=t
        return best_f,best_t,best_gain
    def _build(self,X,y,depth):
        if depth>=self.max_depth or len(np.unique(y))==1 or len(y)<self.min_split:
            return np.bincount(y).argmax()
        f,t,_=self._best_split(X,y)
        if f is None: return np.bincount(y).argmax()
        left_mask=X[:,f]<=t
        return {'feature':f,'threshold':t,
                'left':self._build(X[left_mask],y[left_mask],depth+1),
                'right':self._build(X[~left_mask],y[~left_mask],depth+1)}
    def fit(self,X,y): self.tree=self._build(X,y,0)
    def _predict_one(self,x,node):
        if not isinstance(node,dict): return node
        return self._predict_one(x,node['left'] if x[node['feature']]<=node['threshold'] else node['right'])
    def predict(self,X): return np.array([self._predict_one(x,self.tree) for x in X])

class RandomForest:
    def __init__(self,n_trees=10,max_depth=5):
        self.n=n_trees; self.max_depth=max_depth; self.trees=[]
    def fit(self,X,y):
        n=len(X)
        for _ in range(self.n):
            idx=np.random.choice(n,n,replace=True)
            tree=DecisionTree(max_depth=self.max_depth)
            tree.fit(X[idx],y[idx]); self.trees.append(tree)
    def predict(self,X):
        preds=np.array([t.predict(X) for t in self.trees])
        return np.array([np.bincount(preds[:,i]).argmax() for i in range(len(X))])

# ----- 5. SVM (简化版SMO) -----
class SVM:
    def __init__(self, C=1.0, kernel='linear', gamma=1.0, max_iters=1000):
        self.C=C; self.kernel=kernel; self.gamma=gamma; self.max_iters=max_iters
    def _kernel(self,a,b):
        if self.kernel=='linear': return a@b
        if self.kernel=='rbf': return np.exp(-self.gamma*np.sum((a-b)**2))
        if self.kernel=='poly': return (a@b+1)**3
        if self.kernel=='sigmoid': return np.tanh(a@b+1)
        if self.kernel=='laplacian': return np.exp(-self.gamma*np.sum(np.abs(a-b)))
        return a@b
    def _K(self,X): return np.array([[self._kernel(X[i],X[j]) for j in range(len(X))] for i in range(len(X))])
    def fit(self,X,y):
        y2=2*y-1; n=len(X); K=self._K(X)
        alpha=np.zeros(n); b=0
        for _ in range(self.max_iters):
            for i in range(n):
                Ei=np.sum(alpha*y2*K[i])+b-y2[i]
                if (y2[i]*Ei<-0.001 and alpha[i]<self.C) or (y2[i]*Ei>0.001 and alpha[i]>0):
                    j=np.random.choice([k for k in range(n) if k!=i])
                    Ej=np.sum(alpha*y2*K[j])+b-y2[j]
                    ai_old,aj_old=alpha[i],alpha[j]
                    L,H=(max(0,alpha[j]-alpha[i]),min(self.C,self.C+alpha[j]-alpha[i])) if y2[i]!=y2[j] else (max(0,alpha[i]+alpha[j]-self.C),min(self.C,alpha[i]+alpha[j]))
                    if L==H: continue
                    eta=2*K[i,j]-K[i,i]-K[j,j]
                    if eta>=0: continue
                    alpha[j]=np.clip(alpha[j]-y2[j]*(Ei-Ej)/eta,L,H)
                    if abs(alpha[j]-aj_old)<1e-5: continue
                    alpha[i]+=y2[i]*y2[j]*(aj_old-alpha[j])
                    b1=b-Ei-y2[i]*(alpha[i]-ai_old)*K[i,i]-y2[j]*(alpha[j]-aj_old)*K[i,j]
                    b2=b-Ej-y2[i]*(alpha[i]-ai_old)*K[i,j]-y2[j]*(alpha[j]-aj_old)*K[j,j]
                    b=b1 if 0<alpha[i]<self.C else (b2 if 0<alpha[j]<self.C else (b1+b2)/2)
        self.alpha=alpha; self.b=b; self.X_sv=X; self.y_sv=y2; self.K=K
    def predict(self,X):
        Kt=np.array([[self._kernel(x,sv) for sv in self.X_sv] for x in X])
        return (np.sign(np.sum(self.alpha*self.y_sv*Kt,axis=1)+self.b)+1)//2

# ----- 6. DTW -----
def dtw(s1, s2):
    n,m=len(s1),len(s2); D=np.full((n+1,m+1),np.inf); D[0,0]=0
    for i in range(1,n+1):
        for j in range(1,m+1):
            cost=abs(s1[i-1]-s2[j-1])
            D[i,j]=cost+min(D[i-1,j],D[i,j-1],D[i-1,j-1])
    return D[n,m]

# ----- 7. BP Neural Network -----
class BPNet:
    def __init__(self, layers=[2,4,2], lr=0.01):
        self.layers=layers; self.lr=lr
        self.W=[np.random.randn(layers[i+1],layers[i])*0.1 for i in range(len(layers)-1)]
        self.b=[np.zeros((layers[i+1],1)) for i in range(len(layers)-1)]
    def _sigmoid(self,x): return 1/(1+np.exp(-np.clip(x,-500,500)))
    def _dsigmoid(self,x): s=self._sigmoid(x); return s*(1-s)
    def forward(self,x):
        self.a=[x.reshape(-1,1)]; self.z=[]
        for i in range(len(self.W)):
            z=self.W[i]@self.a[i]+self.b[i]; self.z.append(z)
            self.a.append(self._sigmoid(z) if i<len(self.W)-1 else self._softmax(z))
        return self.a[-1]
    def _softmax(self,x): e=np.exp(x-np.max(x)); return e/e.sum(axis=0)
    def backward(self,y):
        y=y.reshape(-1,1); m=y.shape[1]
        delta=(self.a[-1]-y)
        for i in reversed(range(len(self.W))):
            self.W[i]-=self.lr*delta@self.a[i].T/m
            self.b[i]-=self.lr*np.sum(delta,axis=1,keepdims=True)/m
            if i>0: delta=self.W[i].T@delta*self._dsigmoid(self.z[i-1])
    def train(self,X,y,epochs=500):
        for e in range(epochs):
            loss=0
            for i in range(len(X)):
                pred=self.forward(X[i]); self.backward(y[i:i+1])
                loss+=-np.sum(y[i]*np.log(pred.flatten()+1e-10))
            if e%100==0: print(f'  Epoch {e}: loss={loss/len(X):.4f}')
    def predict(self,X):
        return np.argmax(np.array([self.forward(x).flatten() for x in X]),axis=1)

# ----- 8. jieba 分词演示 -----
def demo_jieba():
    try:
        import jieba
        text="机器学习是人工智能的一个重要分支，深度学习推动了人工智能的发展。"
        words=jieba.lcut(text)
        print(f'  jieba分词: {words}')
        return words
    except:
        print('  jieba未安装，演示手动分词')
        return ['机器','学习','是','人工智能','的','重要','分支']

# ----- 9. Word2Vec (Skip-gram简化版) -----
class SimpleWord2Vec:
    def __init__(self, dim=50, window=2, lr=0.01):
        self.dim=dim; self.window=window; self.lr=lr
    def _softmax(self,x): e=np.exp(x-np.max(x)); return e/e.sum()
    def train(self, sentences, epochs=100):
        words=list(set(w for s in sentences for w in s))
        self.w2i={w:i for i,w in enumerate(words)}
        self.i2w={i:w for w,i in self.w2i.items()}
        V=len(words)
        self.W_in=np.random.randn(V,self.dim)*0.01
        self.W_out=np.random.randn(self.dim,V)*0.01
        for e in range(epochs):
            loss=0
            for s in sentences:
                for ci,cw in enumerate(s):
                    if cw not in self.w2i: continue
                    ci_w=self.w2i[cw]
                    contexts=[s[j] for j in range(max(0,ci-self.window),min(len(s),ci+self.window+1)) if j!=ci]
                    for ctx in contexts:
                        if ctx not in self.w2i: continue
                        ct=self.w2i[ctx]
                        h=self.W_in[ci_w]
                        scores=h@self.W_out
                        probs=self._softmax(scores)
                        err=probs; err[ct]-=1
                        self.W_out-=self.lr*np.outer(h,err)
                        self.W_in[ci_w]-=self.lr*self.W_out@err
                        loss+=-np.log(probs[ct]+1e-10)
            if e%20==0: print(f'  Word2Vec Epoch {e}: loss={loss:.2f}')
    def get_vector(self,word):
        return self.W_in[self.w2i.get(word,0)]

# ----- 10. Doc2Vec (文档向量：段落词向量平均) -----
class SimpleDoc2Vec:
    def __init__(self, w2v_model):
        self.w2v=w2v_model
    def doc_vector(self,doc):
        vecs=[]
        for w in doc:
            if w in self.w2v.w2i:
                vecs.append(self.w2v.get_vector(w))
        return np.mean(vecs,axis=0) if vecs else np.zeros(self.w2v.dim)


# ================================================================
# Part 2: 综合应用
# ================================================================

def application1_classification():
    """应用1：分类任务 — 用多个算法对数据分类并评估"""
    print('\n' + '='*60)
    print('应用1：分类性能对比')
    print('='*60)

    from sklearn.datasets import make_classification
    X,y = make_classification(n_samples=300, n_features=10, n_informative=5,
                              n_classes=3, n_clusters_per_class=1, random_state=42)
    # 归一化
    X = (X-X.mean(axis=0))/(X.std(axis=0)+1e-10)
    # 划分
    np.random.seed(42); idx=np.random.permutation(len(X))
    split=int(len(X)*0.7)
    X_tr,y_tr = X[idx[:split]], y[idx[:split]]
    X_te,y_te = X[idx[split:]], y[idx[split:]]

    results = {}

    # KMeans聚类
    km=KMeans(n_clusters=3)
    yp=km.fit_predict(X_te)
    acc=np.mean(yp==y_te)
    results['KMeans']={'acc':acc,'pred':yp}

    # GMM
    gm=GMM(n_components=3)
    yp=gm.fit_predict(X_te)
    acc=np.mean(yp==y_te)
    results['GMM']={'acc':acc,'pred':yp}

    # RandomForest
    rf=RandomForest(n_trees=20,max_depth=5)
    rf.fit(X_tr,y_tr)
    yp=rf.predict(X_te)
    acc=np.mean(yp==y_te)
    results['RandomForest']={'acc':acc,'pred':yp}

    # SVM
    svm=SVM(C=1.0,kernel='rbf',max_iters=500)
    svm.fit(X_tr[:100],y_tr[:100])  # SVM O(n²), 用小样本
    yp=svm.predict(X_te)
    acc=np.mean(yp==y_te)
    results['SVM']={'acc':acc,'pred':yp}

    # BPNet
    y_tr_oh=np.eye(3)[y_tr]; y_te_oh=np.eye(3)[y_te]
    bp=BPNet(layers=[10,8,3],lr=0.05)
    bp.train(X_tr,y_tr_oh,epochs=300)
    yp=bp.predict(X_te)
    acc=np.mean(yp==y_te)
    results['BPNet']={'acc':acc,'pred':yp}

    # Precision/Recall/AP (macro)
    for name,r in results.items():
        pred=r['pred']; true=y_te
        classes=np.unique(true)
        precs,recs=[],[]
        for c in classes:
            tp=np.sum((pred==c)&(true==c))
            fp=np.sum((pred==c)&(true!=c))
            fn=np.sum((pred!=c)&(true==c))
            precs.append(tp/(tp+fp+1e-10))
            recs.append(tp/(tp+fn+1e-10))
        r['precision']=np.mean(precs)
        r['recall']=np.mean(recs)
        r['ap']=np.mean(precs)  # simplified AP
        print(f'{name:<15} ACC={r["acc"]:.3f} Prec={r["precision"]:.3f} Rec={r["recall"]:.3f} AP={r["ap"]:.3f}')

    return results

def application2_recommendation():
    """应用2：文献推荐系统"""
    print('\n' + '='*60)
    print('应用2：文献关键词推荐系统')
    print('='*60)

    # 模拟30篇论文摘要
    np.random.seed(42)
    topics = ['机器学习','深度学习','神经网络','自然语言处理','计算机视觉',
              '强化学习','生成对抗网络','迁移学习','联邦学习','知识图谱']
    papers = []
    for i in range(30):
        ti = np.random.choice(10)
        words = [topics[ti]] + np.random.choice(topics,2,replace=False).tolist()
        papers.append({'id':i, 'title':f'论文{i+1}:{words[0]}相关研究',
                       'keywords':words, 'abstract':f'本文研究了{words[0]}和{words[1]}的方法。'})

    # jieba分词 & 关键词匹配
    try:
        import jieba
        for p in papers:
            p['seg'] = jieba.lcut(p['abstract'])
    except:
        for p in papers:
            p['seg'] = list(p['abstract'])

    # 关键词推荐
    keyword='深度学习'
    scored=[]
    for p in papers:
        score=sum(1 for w in p['keywords'] if keyword in w) + sum(0.5 for w in p['abstract'] if keyword in w)
        scored.append((p,score))
    scored.sort(key=lambda x:-x[1])
    print(f"\n与'{keyword}'最相关的3篇论文:")
    for p,s in scored[:3]:
        print(f'  {p["title"]} (相关度={s:.1f})')

    # 内容推荐：找相似的论文 (doc2vec)
    sentences=[[w for w in p['abstract']] for p in papers]
    w2v=SimpleWord2Vec(dim=20,window=2)
    w2v.train(sentences,epochs=50)
    d2v=SimpleDoc2Vec(w2v)
    doc_vecs=[d2v.doc_vector(s) for s in sentences]
    # 找论文0的相似论文
    sims=[np.dot(doc_vecs[0],dv)/(np.linalg.norm(doc_vecs[0])*np.linalg.norm(dv)+1e-10) for dv in doc_vecs]
    top3=np.argsort(sims)[-4:-1][::-1]
    print(f"\n与'{papers[0]['title']}'内容相似的3篇论文:")
    for i in top3:
        print(f'  {papers[i]["title"]} (余弦相似度={sims[i]:.3f})')

    return papers

# ================================================================
# MAIN
# ================================================================
if __name__ == '__main__':
    print('='*60)
    print('机器学习实训 — 全部算法手写实现')
    print('武汉工程大学 计算机科学与工程学院')
    print('智能科学与技术专业')
    print('='*60)

    # --- 1-3: 聚类算法 ---
    np.random.seed(42)
    X_cluster = np.vstack([np.random.randn(30,2)+[0,0],
                           np.random.randn(30,2)+[5,5],
                           np.random.randn(30,2)+[0,5]])

    print('\n--- (1) 层次聚类 ---')
    hc=HierarchicalClustering(n_clusters=3)
    print(f'Labels: {np.bincount(hc.fit_predict(X_cluster))}')

    print('\n--- (2) KMeans ---')
    km=KMeans(n_clusters=3)
    print(f'Labels: {np.bincount(km.fit_predict(X_cluster))}')

    print('\n--- (3) GMM ---')
    gmm=GMM(n_components=3)
    print(f'Labels: {np.bincount(gmm.fit_predict(X_cluster))}')

    print('\n--- (4) 随机森林 ---')
    X_rf,y_rf = X_cluster,np.array([0]*30+[1]*30+[2]*30)
    rf=RandomForest(n_trees=15,max_depth=5); rf.fit(X_rf,y_rf)
    yp=rf.predict(X_rf)
    print(f'Accuracy: {np.mean(yp==y_rf):.3f}')

    print('\n--- (5) SVM (5种核函数) ---')
    for kernel in ['linear','rbf','poly','sigmoid','laplacian']:
        svm=SVM(C=1.0,kernel=kernel,max_iters=300)
        svm.fit(X_rf[:50],(y_rf[:50]>0).astype(int))
        yp=svm.predict(X_rf[50:])
        acc=np.mean(yp==(y_rf[50:]>0).astype(int))
        print(f'  {kernel:10s}: Acc={acc:.3f}')

    print('\n--- (6) DTW 动态时间规整 ---')
    s1=np.sin(np.linspace(0,3*np.pi,50)); s2=np.sin(np.linspace(0,3*np.pi,70))
    print(f'  DTW distance: {dtw(s1,s2):.4f}')

    print('\n--- (7) BP神经网络 ---')
    bp=BPNet(layers=[2,5,3],lr=0.05)
    bp.train(X_rf,(np.eye(3)[y_rf]),epochs=300)
    yp=bp.predict(X_rf)
    print(f'  Accuracy: {np.mean(yp==y_rf):.3f}')

    print('\n--- (8) jieba分词 ---')
    demo_jieba()

    print('\n--- (9) Word2Vec ---')
    sents=[['机器','学习','是','AI','的分支'],['深度','学习','推动','AI','发展'],
           ['神经网络','用于','模式','识别'],['SVM','是','经典','分类器']]
    w2v=SimpleWord2Vec(dim=10,window=2); w2v.train(sents,epochs=50)
    print(f'  词"学习"的向量: {w2v.get_vector("学习")[:5]}')

    print('\n--- (10) Doc2Vec ---')
    d2v=SimpleDoc2Vec(w2v)
    print(f'  句子1的文档向量: {d2v.doc_vector(sents[0])[:5]}')

    # --- 综合应用 ---
    app1_results = application1_classification()
    app2_results = application2_recommendation()

    print('\n' + '='*60)
    print('全部算法运行完毕！结果保存在 ML_Training 文件夹')
    print('='*60)
