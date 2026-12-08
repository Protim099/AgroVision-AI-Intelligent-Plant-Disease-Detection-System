import argparse, json
from pathlib import Path
import numpy as np, tensorflow as tf
from tensorflow.keras import layers as L
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
from ai_model.preprocessing import load_image, SIZE

p = argparse.ArgumentParser()
p.add_argument("--data", required=True)
p.add_argument("--arch", choices=["efficientnet", "cnn"], default="efficientnet")
p.add_argument("--batch", type=int, default=32)
p.add_argument("--epochs", type=int, default=30)
p.add_argument("--lr", type=float, default=1e-3)
p.add_argument("--seed", type=int, default=42)
a = p.parse_args()
tf.keras.utils.set_random_seed(a.seed)
out = Path("models"); out.mkdir(exist_ok=True)

classes = sorted(d.name for d in Path(a.data).iterdir() if d.is_dir())
files, y = [], []
for i, c in enumerate(classes):
    for f in (Path(a.data) / c).iterdir():
        if f.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            files.append(str(f)); y.append(i)
# 70 / 15 / 15 stratified split
xtr, xrest, ytr, yrest = train_test_split(files, y, test_size=0.3, stratify=y, random_state=a.seed)
xva, xte, yva, yte = train_test_split(xrest, yrest, test_size=0.5, stratify=yrest, random_state=a.seed)
json.dump(classes, open(out / "class_names.json", "w"))
json.dump({"files": xte, "labels": yte}, open(out / "test_split.json", "w"))

def ds(x, y, shuffle=False):
    d = tf.data.Dataset.from_tensor_slices((x, y))
    if shuffle: d = d.shuffle(len(x), seed=a.seed)
    return d.map(lambda f, l: (load_image(tf.io.read_file(f)), l), tf.data.AUTOTUNE).batch(a.batch).prefetch(tf.data.AUTOTUNE)

inp = L.Input((SIZE, SIZE, 3))
x = L.RandomFlip()(inp); x = L.RandomRotation(0.15)(x); x = L.RandomZoom(0.15)(x); x = L.RandomContrast(0.15)(x)
base = None
if a.arch == "efficientnet":
    base = tf.keras.applications.EfficientNetB0(include_top=False, input_shape=(SIZE, SIZE, 3))
    base.trainable = False
    x = base(x, training=False)
else:
    x = L.Rescaling(1 / 255)(x)
    for n in (32, 64, 128, 256):
        x = L.MaxPooling2D()(L.Conv2D(n, 3, padding="same", activation="relu")(x))
x = L.Dropout(0.3)(L.GlobalAveragePooling2D()(x))
model = tf.keras.Model(inp, L.Dense(len(classes), activation="softmax")(x))

weights = dict(enumerate(compute_class_weight("balanced", classes=np.arange(len(classes)), y=ytr)))
cb = [tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True),
      tf.keras.callbacks.ModelCheckpoint(out / "plant_disease_model.keras", save_best_only=True),
      tf.keras.callbacks.ReduceLROnPlateau(patience=2, factor=0.3)]
train, val, hist = ds(xtr, ytr, True), ds(xva, yva), {}

def fit(lr, start, end):
    model.compile(tf.keras.optimizers.Adam(lr), "sparse_categorical_crossentropy", ["accuracy"])
    h = model.fit(train, validation_data=val, initial_epoch=start, epochs=end, class_weight=weights, callbacks=cb)
    for k, v in h.history.items(): hist.setdefault(k, []).extend(float(i) for i in v)
    return start + len(h.history["loss"])

done = fit(a.lr, 0, min(10, a.epochs) if base else a.epochs)
if base and done < a.epochs:  # fine-tune the top layers, BatchNorm stays frozen
    base.trainable = True
    for layer in base.layers[:-30]: layer.trainable = False
    for layer in base.layers:
        if isinstance(layer, L.BatchNormalization): layer.trainable = False
    fit(a.lr / 100, done, a.epochs)
json.dump(hist, open(out / "history.json", "w"))
