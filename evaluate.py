import json
import numpy as np, tensorflow as tf, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, ConfusionMatrixDisplay, roc_auc_score
from ai_model.preprocessing import load_image

names = json.load(open("models/class_names.json"))
test = json.load(open("models/test_split.json"))
model = tf.keras.models.load_model("models/plant_disease_model.keras")
prob = np.concatenate([model.predict(tf.stack([load_image(tf.io.read_file(f)) for f in test["files"][i:i+32]]), verbose=0)
                       for i in range(0, len(test["files"]), 32)])
y, pred, ids = test["labels"], prob.argmax(1), list(range(len(names)))
report = classification_report(y, pred, labels=ids, target_names=names, output_dict=True, zero_division=0)
auc = roc_auc_score(y, prob, multi_class="ovr", labels=ids) if len(names) > 2 else roc_auc_score(y, prob[:, 1])
json.dump({"report": report, "roc_auc": auc}, open("models/metrics.json", "w"), indent=2)
ConfusionMatrixDisplay.from_predictions(y, pred, labels=ids, display_labels=names, xticks_rotation=90,
                                        ax=plt.subplots(figsize=(16, 16))[1])
plt.tight_layout(); plt.savefig("models/confusion_matrix.png")
print(classification_report(y, pred, labels=ids, target_names=names, zero_division=0), "ROC-AUC:", auc)
