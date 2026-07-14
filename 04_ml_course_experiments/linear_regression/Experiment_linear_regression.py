import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# 中文字体设置
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 生成线性数据

data1 = pd.read_csv('data/regress_data1.csv')
data1.head()

print(f"样本数: {len(data1)}")
print(f"特征: {list(data1.columns)}")
data1.describe()

# 可视化数据分布
fig, ax = plt.subplots(figsize=(10, 6))
ax.scatter(data1['人口'], data1['收益'], alpha=0.6, edgecolors='k')
ax.set_xlabel('人口 (万)', fontsize=14)
ax.set_ylabel('收益 (万元)', fontsize=14)
ax.set_title('人口规模 vs 收益 — 散点图', fontsize=16)
plt.show()