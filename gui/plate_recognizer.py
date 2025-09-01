import os
from datetime import datetime

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms
from torchvision.models import mobilenet_v2


class PlateRecognizer:
    def __init__(self):
        # ---------- Path Setup ----------
        self.SAVE_DIR = "recognized_regions"
        self.SEGMENTED_CHARS_DIR = os.path.join(
            self.SAVE_DIR, "segmented_chars")
        # Directory for full LP results
        self.LP_RESULTS_DIR = os.path.join(self.SAVE_DIR, "lp_results")

        # Directories for preprocessing steps
        self.PREPROCESSING_DIR = os.path.join(
            self.SAVE_DIR, "preprocessing_steps")
        self.GRAYSCALE_DIR = os.path.join(self.PREPROCESSING_DIR, "grayscale")
        self.DENOISED_DIR = os.path.join(self.PREPROCESSING_DIR, "denoised")
        self.BINARIZED_DIR = os.path.join(self.PREPROCESSING_DIR, "binarized")
        self.MORPHOLOGICAL_DIR = os.path.join(
            self.PREPROCESSING_DIR, "morphological")
        self.OTSU_QC_DIR = os.path.join(
            self.PREPROCESSING_DIR, "otsu_qc")
        self.STATE_CLEANUP_DIR = os.path.join(
            self.PREPROCESSING_DIR, "state_cleanup")

        # Directories for saving all contours and bounding boxes before filtering
        self.ALL_CONTOURS_DIR = os.path.join(
            self.PREPROCESSING_DIR, "all_contours")
        self.ALL_BOUNDING_BOXES_DIR = os.path.join(
            self.PREPROCESSING_DIR, "all_bounding_boxes")
        self.NORMALIZED_CHARS_DIR = os.path.join(

            self.PREPROCESSING_DIR, "normalized_chars")

        os.makedirs(self.SEGMENTED_CHARS_DIR, exist_ok=True)
        # Create the new directory
        os.makedirs(self.LP_RESULTS_DIR, exist_ok=True)

        # Create preprocessing directories
        os.makedirs(self.GRAYSCALE_DIR, exist_ok=True)
        os.makedirs(self.DENOISED_DIR, exist_ok=True)
        os.makedirs(self.BINARIZED_DIR, exist_ok=True)
        os.makedirs(self.MORPHOLOGICAL_DIR, exist_ok=True)
        # Create Otsu QC directory
        os.makedirs(self.OTSU_QC_DIR, exist_ok=True)
        # Create state cleanup directory
        os.makedirs(self.STATE_CLEANUP_DIR, exist_ok=True)

        # Create directories for contour visualization
        os.makedirs(self.ALL_CONTOURS_DIR, exist_ok=True)
        os.makedirs(self.ALL_BOUNDING_BOXES_DIR, exist_ok=True)
        # Create normalized chars directory
        os.makedirs(self.NORMALIZED_CHARS_DIR, exist_ok=True)

        # ---------- Load YOLO Model ----------
        self.yolo_model = torch.hub.load(
            'ultralytics/yolov5', 'custom',
            path=r'yolov5\\runs\\train\\exp10\\weights\\best.pt',
            force_reload=False
        )
        print("YOLO model loaded successfully.")

        # ---------- Load Recognition Models ----------
        self.digit_model = mobilenet_v2(pretrained=False)
        self.digit_model.classifier[1] = torch.nn.Linear(
            self.digit_model.last_channel, 10)
        #  Path for your digit recognition model.
        self.digit_model.load_state_dict(torch.load(
            "last_training_number.pth", map_location="cpu"))
        self.digit_model.eval()
        self.arabic_digits = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩']
        print("Digit recognition model loaded successfully.")

        self.letter_model = mobilenet_v2(pretrained=False)
        self.letter_model.classifier[1] = torch.nn.Linear(
            self.letter_model.last_channel, 2)
        # Path for your letter recognition model.
        self.letter_model.load_state_dict(torch.load(
            "last_training_letter.pth", map_location="cpu"))
        self.letter_model.eval()
        self.state_letters = ['ج', 'خ']
        print("Letter recognition model loaded successfully.")

        # ---------- Transforms ----------

        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])

    def _predict_char(self, img_crop, model, classes, base_filename=None, char_type=None, char_idx=None):

        if img_crop is None or img_crop.size == 0:
            return "", 0.0

        # Convert to BGR if grayscale for PIL conversion
        if img_crop.ndim == 2:
            img_crop_bgr = cv2.cvtColor(img_crop, cv2.COLOR_GRAY2BGR)
        else:
            img_crop_bgr = img_crop

        pil_image = Image.fromarray(
            cv2.cvtColor(img_crop_bgr, cv2.COLOR_BGR2RGB))

        # Transformation (resize, to_tensor, normalize)
        tensor = self.transform(pil_image)
        if base_filename and char_type and char_idx is not None:
            # Denormalize first: img = tensor * std + mean
            mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
            std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
            normalized_img_np = (
                tensor * std + mean).permute(1, 2, 0).numpy() * 255
            normalized_img_np = normalized_img_np.astype(np.uint8)
            # Convert back to BGR for OpenCV save
            normalized_img_bgr = cv2.cvtColor(
                normalized_img_np, cv2.COLOR_RGB2BGR)

            self._save_intermediate_step(normalized_img_bgr, self.NORMALIZED_CHARS_DIR,
                                         f"{base_filename}_{char_type}", f"normalized_{char_idx}")

        tensor = tensor.unsqueeze(0)  # Batch dimension for model input

        with torch.no_grad():
            logits = model(tensor)
            probs = F.softmax(logits, dim=1)
            conf, pred = torch.max(probs, 1)
        return classes[pred.item()], conf.item()

    def _predict_state_char(self, img_crop):
        """Choose digit vs letter by higher confidence (kept for completeness)."""

        d, cd = self._predict_char(
            img_crop, self.digit_model, self.arabic_digits)
        l, cl = self._predict_char(
            img_crop, self.letter_model, self.state_letters)
        return d if cd > cl else l

    def _detect_plate_and_regions(self, img):
        """Run YOLO and return (plate_crop, dict of lists for arabic_numeral & state_code, plate_coords)."""
        results = self.yolo_model(img)
        boxes = results.xyxy[0].cpu().numpy()
        plate, regs = None, {"arabic_numeral": [], "state_code": []}
        plate_coords = None  # Store plate coordinates
        for x1, y1, x2, y2, conf, cls in boxes:
            crop = img[int(y1):int(y2), int(x1):int(x2)]
            if int(cls) == 0:  # full plate
                plate = crop
                plate_coords = (int(x1), int(y1), int(x2), int(y2))
            elif int(cls) == 1:  # arabic_numeral region
                regs["arabic_numeral"].append(crop)
            elif int(cls) == 2:  # state_code region
                regs["state_code"].append(crop)
        return plate, regs, plate_coords  # Return coordinates as before

    def _save_intermediate_step(self, image, directory, base_filename, step_name):

        if image is not None and image.size > 0:
            filename = os.path.join(
                directory, f"{base_filename}_{step_name}.jpg")
            cv2.imwrite(filename, image)
            # print(f"Saved: {filename}") # Optional: for debugging

    # ---------- NEW: preprocessing for contour-based segmentation ----------
    def _preprocess_for_segmentation(self, region, base_filename, region_type):

        if region is None or region.size == 0:
            return None

        # Unique identifier for this specific region within the plate
        region_id = f"{base_filename}_{region_type}"

        # 1. Grayscale Conversion
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        self._save_intermediate_step(
            gray, self.GRAYSCALE_DIR, region_id, "grayscale")

        # 2. Noise Reduction (Median Blur)
        denoised = cv2.medianBlur(gray, 3)
        self._save_intermediate_step(
            denoised, self.DENOISED_DIR, region_id, "denoised")

        # 3. Binarization / Adaptive Gaussian Thresholding
        bin_img = cv2.adaptiveThreshold(
            denoised, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            25,   # block size (odd)
            5     # C
        )
        self._save_intermediate_step(
            bin_img, self.BINARIZED_DIR, region_id, "binarized")

        #  Otsu to the denoised grayscale image for comparison
        _, otsu_bin = cv2.threshold(
            denoised, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        self._save_intermediate_step(
            otsu_bin, self.OTSU_QC_DIR, region_id, "otsu_qc")

        # 5. Morphological Processing (Closing)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        morph_closed = cv2.morphologyEx(
            bin_img, cv2.MORPH_CLOSE, kernel, iterations=1)
        self._save_intermediate_step(
            morph_closed, self.MORPHOLOGICAL_DIR, region_id, "morphological")

        return morph_closed  # Return the final preprocessed binary image

    # ---------- NEW: contour-based character segmentation ----------
    def _segment_by_contours(self, region, base_filename, region_type, rtl=False):

        # Calling the updated preprocessing function, which now returns the final binary image
        preprocessed_binary_img = self._preprocess_for_segmentation(
            region, base_filename, region_type)
        if preprocessed_binary_img is None:
            return [], None  # Return empty list and None for binary image if region invalid

        contours, _ = cv2.findContours(
            preprocessed_binary_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Converting binary image to BGR to draw colored contours
        all_contours_img = cv2.cvtColor(
            preprocessed_binary_img, cv2.COLOR_GRAY2BGR)
        cv2.drawContours(all_contours_img, contours, -1,
                         (0, 255, 0), 2)  # Draw all contours in green
        self._save_intermediate_step(all_contours_img, self.ALL_CONTOURS_DIR,
                                     f"{base_filename}_{region_type}", "all_contours")

        all_boxes_img = region.copy()
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            cv2.rectangle(all_boxes_img, (x, y), (x+w, y+h),
                          (0, 0, 255), 2)  # Draw boxes in red
        self._save_intermediate_step(all_boxes_img, self.ALL_BOUNDING_BOXES_DIR,
                                     f"{base_filename}_{region_type}", "all_bounding_boxes")

        H, W = preprocessed_binary_img.shape
        boxes = []
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            area = w * h
            ar = w / max(h, 1)

            # Filters
            # Filters based on  Sudanese plate character characteristics
            # Character height must be between 25% and 100% of region height
            if h < int(0.25 * H) or h > H:
                continue
            if area < 0.002 * W * H:  # Character area must be at least 0.2% of region area
                continue
            # Aspect ratio (width/height) should be within 0.1 to 1.5
            if ar < 0.1 or ar > 1.5:
                continue

            pad = 5
            x0 = max(0, x - pad)
            y0 = max(0, y - pad)
            x1 = min(W, x + w + pad)
            y1 = min(H, y + h + pad)
            boxes.append((x0, y0, x1, y1))

        boxes.sort(key=lambda b: b[0], reverse=rtl)
        return [region[y0:y1, x0:x1] for (x0, y0, x1, y1) in boxes], preprocessed_binary_img

    # ---------- Old projection splitter (unused now, but left for fallback) ----------

    def _segment_by_projection(self, region):
        """Horizontal+vertical projection → list of char crops in L→R order."""
        if region is None or region.size == 0:
            return []
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        _, bin_img = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        h, w = bin_img.shape
        # horizontal projection
        row_sum = np.sum(bin_img == 255, axis=1)
        thresh_row = w * 0.1
        rows = np.where(row_sum > thresh_row)[0]
        y0, y1 = (rows[0], rows[-1]) if rows.size else (0, h)
        line = bin_img[y0:y1, :]
        # vertical projection
        col_sum = np.sum(line == 255, axis=0)
        thresh_col = (y1 - y0) * 0.1
        regions = []
        in_char = False
        start_x = 0
        for x, val in enumerate(col_sum):
            if val > thresh_col and not in_char:
                in_char, start_x = True, x
            elif val <= thresh_col and in_char:
                in_char = False
                crop = region[y0:y1, max(0, start_x - 2):min(w, x + 2)]
                regions.append((start_x, crop))
        if in_char:  # Last char to end of image
            crop = region[y0:y1, max(0, start_x - 2):w]
            regions.append((start_x, crop))
        regions.sort(key=lambda t: t[0])
        return [crop for _, crop in regions]

    def _get_binary_image(self, img_region):
        """Converts an image region to its binary version (using Otsu for general purpose)."""
        if img_region is None or img_region.size == 0:
            return None
        # Ensure image is grayscale before thresholding if it's BGR
        if img_region.ndim == 3:
            gray = cv2.cvtColor(img_region, cv2.COLOR_BGR2GRAY)
        else:
            gray = img_region
        _, binary = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        return binary

    def _save_segmented_chars(self, char_list, prefix, base_filename):
        """Saves individual segmented character images."""
        for i, char_img in enumerate(char_list):
            if char_img is not None and char_img.size > 0:
                cv2.imwrite(os.path.join(self.SEGMENTED_CHARS_DIR,
                                         f"{base_filename}_{prefix}_char_{i}.jpg"), char_img)
                # The binary character images are often needed for further analysis or QC
                binary_char = self._get_binary_image(char_img)
                if binary_char is not None:
                    cv2.imwrite(os.path.join(
                        self.SEGMENTED_CHARS_DIR, f"{base_filename}_{prefix}_char_{i}_binary.jpg"), binary_char)

    def _save_results(self, original_plate_img, arabic_num_region_original, preprocessed_arabic_num_region_binary,
                      state_code_region_original, state_code_split_x, preprocessed_state_code_region_after_cleanup,
                      arabic_chars, state_digit_chars, state_letter_chars,
                      recognized_plate_number, base_filename):
        """
        Saves various images: original plate, original regions, preprocessed binary regions,
        and segmented characters. Draws a split line on the state code region.
        """
        full_path_base_filename = os.path.join(
            self.LP_RESULTS_DIR, base_filename)

        # 1. Save Original Detected Full Plate
        if original_plate_img is not None:
            cv2.imwrite(
                f"{full_path_base_filename}_original_full_LP.jpg", original_plate_img)

        #  Save Original Cropped Arabic Numeral Region (Bottom Block)
        if arabic_num_region_original is not None:
            cv2.imwrite(
                f"{full_path_base_filename}_arabic_num_region_original.jpg", arabic_num_region_original)
            # Save the preprocessed binary version of Arabic numeral region (Output of step 5)
            if preprocessed_arabic_num_region_binary is not None:
                cv2.imwrite(f"{full_path_base_filename}_arabic_num_region_preprocessed_binary.jpg",
                            preprocessed_arabic_num_region_binary)
            self._save_segmented_chars(arabic_chars, "arabic", base_filename)

        #  Save Original Cropped State Code Region (Upper Block)

        if state_code_region_original is not None:
            # Save the original state code region
            cv2.imwrite(
                f"{full_path_base_filename}_state_code_region_original.jpg", state_code_region_original)

            # Save the state code region after cleanup (Step 6)
            if preprocessed_state_code_region_after_cleanup is not None:
                self._save_intermediate_step(preprocessed_state_code_region_after_cleanup, self.STATE_CLEANUP_DIR,
                                             f"{base_filename}_state_code", "cleanup")

            if preprocessed_state_code_region_after_cleanup is not None:
                state_code_with_split_line = preprocessed_state_code_region_after_cleanup.copy()
            else:  # Fallback to original if cleanup wasn't done/saved for some reason
                state_code_with_split_line = state_code_region_original.copy()

            # Draw a vertical line at the calculated split point

            if state_code_split_x is not None:
                cv2.line(state_code_with_split_line, (state_code_split_x, 0),
                         (state_code_split_x,
                          state_code_with_split_line.shape[0]),
                         (0, 255, 0), 2)
            cv2.imwrite(f"{full_path_base_filename}_state_code_region_split_line.jpg",
                        state_code_with_split_line)

            self._save_segmented_chars(
                state_digit_chars, "state_digit", base_filename)
            self._save_segmented_chars(
                state_letter_chars, "state_letter", base_filename)

    def recognize_plate(self, image_input):
        img = image_input.copy()

        # YOLO: full plate + subregions + coords
        plate_original, parts, plate_coords = self._detect_plate_and_regions(
            img)
        if plate_original is None:
            return {"error": "No plate detected"}

        # Generate a unique base filename for this plate recognition event
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        temp_recognized_plate_number = "UNKNOWN"  # Placeholder before full recognition
        base_filename = f"{temp_recognized_plate_number}_{timestamp}"

        arabic_num_region_original = None
        preprocessed_arabic_num_region_binary = None
        arabic_chars = []

        state_code_region_original = None
        state_code_split_x = None  # To store the split point for drawing

        preprocessed_state_code_region_after_cleanup = None
        state_digit_chars, state_letter_chars = [], []

        # ---------- Arabic numerals (bottom row) ----------
        arabic_number = ""
        if parts["arabic_numeral"]:
            arabic_num_region_original = parts["arabic_numeral"][0]
            arabic_chars, preprocessed_arabic_num_region_binary = self._segment_by_contours(
                arabic_num_region_original, base_filename, "arabic_numeral", rtl=False)
            raw, confs = [], []
            for i, ch in enumerate(arabic_chars):
                d, c = self._predict_char(
                    ch, self.digit_model, self.arabic_digits, base_filename, "arabic", i)  # Pass args
                raw.append(d)
                confs.append(c)
            filt = [d for d, c in zip(raw, confs) if c >= 0.7]
            arabic_number = "".join(filt)[:5].lstrip('٠')
        # ---------- State code (left digits + right letters) ----------
        state_digits = ""
        state_letters_out = ""

        if parts["state_code"]:
            state_code_region_original = parts["state_code"][0]
            h = state_code_region_original.shape[0]
            cropped_state_region = state_code_region_original[:int(h * 0.7), :]
            preprocessed_state_code_region_after_cleanup = cropped_state_region.copy()

            state_code_split_x = int(cropped_state_region.shape[1] * 0.4)

            left = cropped_state_region[:, :state_code_split_x]
            right = cropped_state_region[:, state_code_split_x:]
            state_digit_chars, _ = self._segment_by_contours(
                left, base_filename, "state_digit", rtl=False)
            cnt = 0
            for i, ch in enumerate(state_digit_chars):
                d, c = self._predict_char(
                    ch, self.digit_model, self.arabic_digits, base_filename, "state_digit", i)  # Pass args
                if c >= 0.8:
                    state_digits += d
                    cnt += 1
                if cnt == 2:
                    break
            state_digits = state_digits[:2].lstrip('٠')

            # letters (max 2, unique)
            state_letter_chars, _ = self._segment_by_contours(
                right, base_filename, "state_letter", rtl=False)
            seen = set()
            #  Pass index for normalized char saving
            for i, ch in enumerate(state_letter_chars):
                l, c = self._predict_char(
                    ch, self.letter_model, self.state_letters, base_filename, "state_letter", i)  # Pass args
                if c >= 0.8 and l not in seen:
                    state_letters_out += l
                    seen.add(l)
                if len(seen) == 2:
                    break

        # ---------- Compose final string + persist artifacts ----------
        full_plate_number = f"{arabic_number} {state_digits}{state_letters_out}".strip(
        )

        # Update the base filename with the recognized plate number for clarity in saved files
        final_base_filename = f"{full_plate_number}_{timestamp}"

        # Save all results
        self._save_results(
            original_plate_img=plate_original,
            arabic_num_region_original=arabic_num_region_original,
            preprocessed_arabic_num_region_binary=preprocessed_arabic_num_region_binary,
            state_code_region_original=state_code_region_original,
            state_code_split_x=state_code_split_x,
            preprocessed_state_code_region_after_cleanup=preprocessed_state_code_region_after_cleanup,  # NEW: Pass this
            arabic_chars=arabic_chars,
            state_digit_chars=state_digit_chars,
            state_letter_chars=state_letter_chars,
            recognized_plate_number=full_plate_number,
            base_filename=final_base_filename  # Pass the final base filename
        )

        # Return same shape the GUI/CameraManager expects
        return {
            "full_plate": full_plate_number,
            "arabic_numeral": arabic_number,
            "state_code": state_digits + state_letters_out,
            "plate_coords": plate_coords
        }
