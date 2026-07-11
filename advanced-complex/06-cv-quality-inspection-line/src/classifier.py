"""TFLite defect classifier wrapper.

Expects a model with a single float32 input tensor of shape
(1, INPUT_SIZE[1], INPUT_SIZE[0], 3) normalized to [0, 1], and a single
softmax output tensor of shape (1, len(LABELS)) matching config.LABELS order.
Train/export your own model (e.g. via Teachable Machine or a Keras
MobileNetV2 fine-tune) to this path and shape for a real deployment.
"""
import numpy as np
import cv2

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    from tensorflow.lite.python.interpreter import Interpreter

import config


class DefectClassifier:
    def __init__(self, model_path: str = config.MODEL_PATH):
        self.interpreter = Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()

    def classify(self, frame) -> tuple[str, float]:
        img = cv2.resize(frame, config.INPUT_SIZE)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        img = np.expand_dims(img, axis=0)

        self.interpreter.set_tensor(self.input_details[0]["index"], img)
        self.interpreter.invoke()
        output = self.interpreter.get_tensor(self.output_details[0]["index"])[0]

        idx = int(np.argmax(output))
        return config.LABELS[idx], float(output[idx])
