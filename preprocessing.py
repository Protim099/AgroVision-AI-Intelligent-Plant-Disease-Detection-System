import tensorflow as tf
SIZE = 224

def load_image(data):
    """Shared by training and inference. EfficientNet normalizes 0-255 input itself."""
    img = tf.io.decode_image(data, channels=3, expand_animations=False)
    return tf.image.resize(img, (SIZE, SIZE))
