"""
BiLSTM vs LSTM — Reuters-21578 新闻多主题分类对比实验
深度学习综合作业  |  孙刘阳  |  2321100115  |  2026.6.29

精简版：4个核心对比模型，预计30-40分钟（CPU）
"""
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import time, warnings
warnings.filterwarnings('ignore')
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ===== 1. 加载数据 =====
print("1. 加载Reuters-21578...")
from tensorflow.keras.datasets import reuters
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.utils import to_categorical
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Bidirectional, Dropout, Dense
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras.regularizers import l2
from sklearn.model_selection import train_test_split
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                              f1_score, confusion_matrix)
from gensim.models import Word2Vec
import pandas as pd

max_features = 10000
maxlen = 200
embedding_dim = 128

(x_train, y_train), (x_test, y_test) = reuters.load_data(
    path="reuters.npz", num_words=max_features, test_split=0.2, seed=113)
num_classes = int(max(y_train) + 1)
print(f"训练:{len(x_train)} 测试:{len(x_test)} 类别:{num_classes}")

# pad
x_train_pad = pad_sequences(x_train, maxlen=maxlen)
x_test_pad = pad_sequences(x_test, maxlen=maxlen)
y_train_cat = to_categorical(y_train, num_classes)
y_test_cat = to_categorical(y_test, num_classes)

# 验证集
x_tr, x_val, y_tr, y_val = train_test_split(
    x_train_pad, y_train_cat, test_size=0.2, random_state=42, stratify=y_train)

# ===== 2. Word2Vec =====
print("2. 训练Word2Vec...")
word_index = reuters.get_word_index()
idx2word = {v+3: k for k, v in word_index.items()}
idx2word[0] = '<PAD>'; idx2word[1] = '<START>'; idx2word[2] = '<OOV>'
sentences = [[idx2word.get(i, '<OOV>') for i in s if i >= 3] for s in x_train]
w2v = Word2Vec(sentences, vector_size=embedding_dim, window=5, min_count=1,
               workers=4, epochs=10)
embed_matrix = np.zeros((max_features, embedding_dim))
for i in range(max_features):
    w = idx2word.get(i, '')
    if w in w2v.wv: embed_matrix[i] = w2v.wv[w]
print(f"完成, 覆盖:{sum(1 for i in range(max_features) if idx2word.get(i,'') in w2v.wv)}/{max_features}")

# ===== 3. 类权重 =====
counts = Counter(y_train)
class_weight = {c: len(y_train)/(num_classes*counts.get(c,1)) for c in range(num_classes)}

# ===== 4. 构建模型 =====
def make_model(bidirectional=True, use_pretrained=False):
    m = Sequential()
    if use_pretrained:
        m.add(Embedding(max_features, embedding_dim, weights=[embed_matrix],
                        trainable=False, input_length=maxlen))
    else:
        m.add(Embedding(max_features, embedding_dim, input_length=maxlen))
    lstm_layer = LSTM(64, dropout=0.5, recurrent_dropout=0.2, kernel_regularizer=l2(1e-4))
    if bidirectional:
        m.add(Bidirectional(lstm_layer))
    else:
        m.add(lstm_layer)
    m.add(Dropout(0.5))
    m.add(Dense(64, activation='relu', kernel_regularizer=l2(1e-4)))
    m.add(Dropout(0.3))
    m.add(Dense(num_classes, activation='softmax'))
    m.compile(optimizer=Adam(0.001), loss='categorical_crossentropy', metrics=['accuracy'])
    return m

# ===== 5. 训练函数 =====
def train(m, name):
    print(f"\n{'='*50}\n训练: {name}\n{'='*50}")
    t0 = time.time()
    h = m.fit(x_tr, y_tr, validation_data=(x_val, y_val),
              epochs=12, batch_size=64, class_weight=class_weight,
              callbacks=[EarlyStopping(monitor='val_accuracy', patience=4,
                         restore_best_weights=True, verbose=1)], verbose=2)
    t = time.time() - t0
    yp = np.argmax(m.predict(x_test_pad, verbose=0), axis=1)
    acc = accuracy_score(y_test, yp)
    f1 = f1_score(y_test, yp, average='macro', zero_division=0)
    print(f"{name}: Acc={acc:.4f} F1={f1:.4f} Time={t:.0f}s")
    return {'name':name, 'model':m, 'history':h, 'y_pred':yp,
            'acc':acc, 'f1':f1, 'time':t}

# ===== 6. 训练4个核心模型 =====
results = {}
results['LSTM']      = train(make_model(False, False), "LSTM(随机嵌入)")
results['BiLSTM']    = train(make_model(True, False),  "BiLSTM(随机嵌入)")
results['BiLSTM_W2V'] = train(make_model(True, True),  "BiLSTM(预训练Word2Vec)")

# 第4个模型：增加LSTM单元数
m128 = Sequential([
    Embedding(max_features, embedding_dim, input_length=maxlen),
    Bidirectional(LSTM(128, dropout=0.5, recurrent_dropout=0.2, kernel_regularizer=l2(1e-4))),
    Dropout(0.5), Dense(64, activation='relu', kernel_regularizer=l2(1e-4)),
    Dropout(0.3), Dense(num_classes, activation='softmax')
])
m128.compile(optimizer=Adam(0.001), loss='categorical_crossentropy', metrics=['accuracy'])
results['BiLSTM_U128'] = train(m128, "BiLSTM(units=128)")

# ===== 7. 可视化 =====
print("\n7. 生成可视化...")
fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# Loss
ax = axes[0,0]
for k in ['LSTM','BiLSTM','BiLSTM_W2V']:
    r = results[k]
    ax.plot(r['history'].history['loss'], '--', alpha=0.4)
    ax.plot(r['history'].history['val_loss'], '-', label=f"{r['name']}_val")
ax.set_title('Loss曲线'); ax.set_xlabel('Epoch'); ax.legend(fontsize=7); ax.grid(alpha=0.3)

# Accuracy
ax = axes[0,1]
for k in ['LSTM','BiLSTM','BiLSTM_W2V']:
    r = results[k]
    ax.plot(r['history'].history['val_accuracy'], '-', label=r['name'])
ax.set_title('验证准确率'); ax.set_xlabel('Epoch'); ax.legend(fontsize=8); ax.grid(alpha=0.3)

# 性能柱状图
ax = axes[1,0]
names = [r['name'] for r in results.values()]
accs = [r['acc'] for r in results.values()]
f1s = [r['f1'] for r in results.values()]
x = np.arange(len(names))
w = 0.35
ax.bar(x-w/2, accs, w, label='Accuracy', color='#3498db')
ax.bar(x+w/2, f1s, w, label='Macro-F1', color='#e74c3c')
ax.set_xticks(x); ax.set_xticklabels(names, fontsize=9)
ax.set_ylabel('Score'); ax.set_title('性能对比'); ax.legend(); ax.grid(alpha=0.3, axis='y')
ax.set_ylim(0, 1)

# 训练时间
ax = axes[1,1]
times = [r['time'] for r in results.values()]
bars = ax.bar(names, times, color=['#e74c3c','#3498db','#2ecc71','#f39c12'], edgecolor='black')
for b, t in zip(bars, times): ax.text(b.get_x()+b.get_width()/2, b.get_height()+3, f'{t:.0f}s', ha='center', fontweight='bold')
ax.set_ylabel('训练时间(s)'); ax.set_title('训练时间'); ax.grid(alpha=0.3, axis='y')

plt.suptitle('Reuters-21578 BiLSTM vs LSTM 对比实验', fontsize=16)
plt.tight_layout(); plt.savefig('results_comparison.png', dpi=150); plt.show()
print("已保存: results_comparison.png")

# 混淆矩阵（最佳模型）
best_key = max(results, key=lambda k: results[k]['f1'])
best = results[best_key]
fig, ax = plt.subplots(figsize=(10, 8))
top10 = [c[0] for c in counts.most_common(10)]
cm = confusion_matrix(y_test, best['y_pred'])
cm_sub = cm[np.ix_(top10, top10)]
sns.heatmap(cm_sub, annot=True, fmt='d', cmap='Blues', xticklabels=top10, yticklabels=top10)
ax.set_xlabel('预测'); ax.set_ylabel('真实')
ax.set_title(f'混淆矩阵 — {best["name"]} — Top10类别'); plt.tight_layout()
plt.savefig('confusion_matrix.png', dpi=150); plt.show()
print("已保存: confusion_matrix.png")

# ===== 8. 结果导出 =====
rows = []
for r in results.values():
    rows.append({'模型': r['name'], '准确率': f"{r['acc']:.4f}", 'Macro-F1': f"{r['f1']:.4f}", '训练时间': f"{r['time']:.0f}s"})
df = pd.DataFrame(rows)
print("\n===== 结果汇总 =====")
print(df.to_string(index=False))
df.to_csv('results_summary.csv', index=False, encoding='utf-8-sig')
print("\n已保存: results_summary.csv")
print(f"\n最佳模型: {best['name']} — Acc={best['acc']:.4f} F1={best['f1']:.4f}")
print("实验完成!")
