"""TFLite species classifier wrapper.

Same interface pattern as the quality-inspection line's defect classifier:
a single float32 input tensor (1, H, W, 3) normalized to [0,1], softmax
output matching config.LABELS order. Supply your own model trained on your
local fauna (e.g. a MobileNetV2 transfer-learned on iNaturalist crops).
"""
import numpy as np
import cv2

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    from tensorflow.lite.python.interpreter import Interpreter

import config


class SpeciesClassifier:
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


def sharpness_score(frame) -> float:
    """Laplacian variance — higher means sharper/more in-focus."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var()
