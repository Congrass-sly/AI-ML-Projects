from tensorflow.keras.utils import plot_model

def visualize_model(model):
    plot_model(
        model,
        to_file='./cnn_model_structure.png',
        show_shapes=True,
        show_layer_names=True
    )
    print("✅ 模型结构图已保存为 cnn_model_structure.png")