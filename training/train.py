"""
AcneScan - Training script (EfficientNetB0 transfer learning)

Meniru konfigurasi pada notebook acneScan_Prediction.ipynb:
  - Input 150x150x3, augmentasi, EfficientNetB0 (ImageNet, all layers trainable)
  - GlobalAveragePooling2D -> Dense(1024) -> BN -> Dropout(0.6)
                             -> Dense(512)  -> BN -> Dropout(0.5) -> Dense(5, softmax)
  - Loss: categorical_crossentropy, Optimizer: Adam(1e-4, amsgrad)
  - Class weight 'balanced', ReduceLROnPlateau, EarlyStopping

Penting: TIDAK ada normalisasi /255 maupun efficientnet.preprocess_input,
sesuai notebook. Skrip inferensi (app/model_service.py) memakai cara yang sama.

Contoh:
  python training/train.py --epochs 10
  python training/train.py --epochs 3 --batch-size 16
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.utils import class_weight as sk_class_weight
from tensorflow.keras import Model, layers
from tensorflow.keras.applications import EfficientNetB0
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.optimizers import Adam

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = ROOT / "Acne Dataset"
DEFAULT_MODEL_DIR = ROOT / "models"

# Label classes are fixed in the same order as the notebook. The test folder also contains a
# personal "google" screenshot folder, so class_names must be given explicitly to avoid a 6th class.
CLASS_NAMES = ["Blackheads", "Cyst", "Papules", "Pustules", "Whiteheads"]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train AcneScan EfficientNetB0 classifier")
    p.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    p.add_argument("--model-dir", default=str(DEFAULT_MODEL_DIR))
    p.add_argument("--epochs", type=int, default=10)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--img-size", type=int, default=150)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--no-augmentation", action="store_true")
    p.add_argument(
        "--eval-only",
        action="store_true",
        help="Lewati training, hanya evaluasi checkpoint yang sudah ada",
    )
    return p.parse_args()


def seed_everything(seed: int) -> None:
    np.random.seed(seed)
    tf.random.set_seed(seed)


def build_datasets(data_dir: Path, img_size: int, batch_size: int, seed: int):
    common = dict(
        batch_size=batch_size,
        image_size=(img_size, img_size),
        label_mode="categorical",
        class_names=CLASS_NAMES,
    )
    train_ds = tf.keras.utils.image_dataset_from_directory(
        directory=str(data_dir / "train"), shuffle=True, seed=seed, **common
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(directory=str(data_dir / "valid"), **common)
    test_ds = tf.keras.utils.image_dataset_from_directory(directory=str(data_dir / "test"), **common)

    train_ds = train_ds.cache().prefetch(buffer_size=tf.data.AUTOTUNE)
    val_ds = val_ds.cache().prefetch(buffer_size=tf.data.AUTOTUNE)
    test_ds = test_ds.cache().prefetch(buffer_size=tf.data.AUTOTUNE)

    class_names = list(CLASS_NAMES)
    return train_ds, val_ds, test_ds, class_names


def build_augmentation(img_size: int) -> tf.keras.Sequential:
    return tf.keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.2),
            layers.RandomZoom(height_factor=0.1),
            layers.RandomBrightness(0.1),
            layers.RandomContrast(0.2),
            layers.GaussianNoise(0.02),
            layers.Resizing(height=img_size, width=img_size),
        ],
        name="data_augmentation",
    )


def create_model(img_size: int, num_classes: int, augmentation) -> Model:
    base = EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_shape=(img_size, img_size, 3),
    )
    for layer in base.layers[:-50]:
        layer.trainable = True

    reg = tf.keras.regularizers.l2(0.005)
    inputs = layers.Input(shape=(img_size, img_size, 3), name="input_layer")
    x = augmentation(inputs)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D(name="global_average_pooling2d")(x)
    x = layers.Dense(1024, activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.6)(x)
    x = layers.Dense(512, activation="relu", kernel_regularizer=reg)(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(num_classes, activation="softmax", kernel_regularizer=reg, name="acne_class")(x)

    model = Model(inputs=inputs, outputs=outputs, name="acnescan_model")
    model.compile(
        optimizer=Adam(learning_rate=1e-4, beta_1=0.9, beta_2=0.999, epsilon=1e-07, amsgrad=True),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def compute_class_weights(train_ds, class_names) -> dict[int, float]:
    labels = np.concatenate([np.argmax(y.numpy(), axis=1) for _, y in train_ds])
    weights = sk_class_weight.compute_class_weight(
        class_weight="balanced", classes=np.unique(labels), y=labels
    )
    return {int(k): float(v) for k, v in enumerate(weights)}


def main() -> None:
    args = parse_args()
    seed_everything(args.seed)
    tf.config.threading.set_intra_op_parallelism_threads(max(1, os.cpu_count() or 1))

    data_dir = Path(args.data_dir)
    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "acnescan.keras"

    print("=" * 62)
    print("AcneScan - Training EfficientNetB0")
    print("=" * 62)
    print(f"TensorFlow {tf.__version__} | GPU: {tf.config.list_physical_devices('GPU') or 'tidak ada (CPU)'}")

    train_ds, val_ds, test_ds, class_names = build_datasets(
        data_dir, args.img_size, args.batch_size, args.seed
    )
    print(f"Kelas   : {class_names}")
    print(f"Train   : {tf.data.experimental.cardinality(train_ds).numpy() * args.batch_size} gambar (perkiraan)")
    print(f"Val/Test: {tf.data.experimental.cardinality(val_ds).numpy() * args.batch_size} / "
          f"{tf.data.experimental.cardinality(test_ds).numpy() * args.batch_size}")

    augmentation = tf.keras.Identity() if args.no_augmentation else build_augmentation(args.img_size)
    class_weights = compute_class_weights(train_ds, class_names)
    print(f"Class weight: {class_weights}")

    history = None
    train_seconds = 0.0
    if args.eval_only:
        if not model_path.is_file():
            sys.exit(f"[ERROR] Model belum ada: {model_path}. Jalankan training dulu tanpa --eval-only.")
        print("\nMode --eval-only: melewati training, hanya mengevaluasi checkpoint.\n")
    else:
        model = create_model(args.img_size, len(class_names), augmentation)
        model.summary()

        callbacks = [
            ModelCheckpoint(
                filepath=str(model_path),
                monitor="val_accuracy",
                mode="max",
                save_best_only=True,
                save_weights_only=False,
                verbose=1,
            ),
            ReduceLROnPlateau(monitor="val_accuracy", factor=0.8, patience=2, min_lr=1e-7, verbose=1),
            EarlyStopping(monitor="val_loss", patience=6, restore_best_weights=True, verbose=1),
        ]

        print(f"\nMulai training ({args.epochs} epoch) -> {model_path}\n")
        started = time.time()
        history = model.fit(
            train_ds,
            epochs=args.epochs,
            validation_data=val_ds,
            callbacks=callbacks,
            class_weight=class_weights,
        )
        train_seconds = time.time() - started

    # Evaluate best checkpoint on test set (butuh compile agar metrics terpasang)
    best = tf.keras.models.load_model(model_path, compile=False)
    best.compile(loss="categorical_crossentropy", metrics=["accuracy"])
    loss, accuracy = best.evaluate(test_ds, verbose=0, return_dict=False)
    y_true = np.concatenate([y.numpy() for _, y in test_ds], axis=0)
    y_pred = best.predict(test_ds, verbose=0)
    y_pred_idx = np.argmax(y_pred, axis=1)
    y_true_idx = np.argmax(y_true, axis=1)

    macro_f1 = float(f1_score(y_true_idx, y_pred_idx, average="macro"))
    report = classification_report(y_true_idx, y_pred_idx, target_names=class_names, zero_division=0)
    cm = confusion_matrix(y_true_idx, y_pred_idx).tolist()

    print("\n" + "=" * 62)
    print("HASIL EVALUASI (test set)")
    print("=" * 62)
    print(f"Loss     : {loss:.4f}")
    print(f"Accuracy : {accuracy:.4f}")
    print(f"Macro F1 : {macro_f1:.4f}")
    print(f"Waktu    : {train_seconds/60:.1f} menit")
    print("\nClassification report:\n" + report)

    hist = history.history if history is not None else {}
    (model_dir / "labels.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    (model_dir / "config.json").write_text(
        json.dumps(
            {
                "img_size": args.img_size,
                "num_classes": len(class_names),
                "base_model": "EfficientNetB0",
                "pretrained_weights": "ImageNet",
                "normalization": "none (0-255 float32, sama dengan notebook)",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (model_dir / "metrics.json").write_text(
        json.dumps(
            {
                "test_loss": float(loss),
                "test_accuracy": float(accuracy),
                "test_macro_f1": macro_f1,
                "val_accuracy_final": float(hist["val_accuracy"][-1]) if hist.get("val_accuracy") else None,
                "val_loss_final": float(hist["val_loss"][-1]) if hist.get("val_loss") else None,
                "train_seconds": round(train_seconds, 1),
                "epochs_run": len(hist.get("loss", [])),
                "class_names": class_names,
                "confusion_matrix": cm,
                "classification_report": report,
                "class_weights": {class_names[k]: v for k, v in class_weights.items()},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (model_dir / "history.json").write_text(
        json.dumps({k: [float(v) for v in vals] for k, vals in hist.items()}, indent=2),
        encoding="utf-8",
    )

    print(f"\n[SELESAI] Artefak tersimpan di: {model_dir}")


if __name__ == "__main__":
    main()
