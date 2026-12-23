"""Blur reviewer names / avatars in the Google Maps review sidebar, frame by frame.

How it works
------------
The review list scrolls, so a fixed blur box would not follow the names. But every review
has the same layout, relative to its *star row*:

        avatar + name        (about  ys-72 .. ys-30)
        "Local Guide · N Rezensionen"  (about ys-40 .. ys-20)
        ★★★★★  vor 2 Monaten  <- star row, centre y = ys

The first star (yellow, ~14 px) always sits at x ~ 105..120. We find those yellow blobs
in every frame and blur the header block above each of them. No OCR, no ML, deterministic.

Known limit: a name that is half scrolled in at the *bottom* edge has no visible stars yet,
so the bottom strip is softly blurred too (`bottom_fade`). Names mentioned *inside* review
text are not detected - use `rects:` in config.yaml for those.
"""
from __future__ import annotations

import cv2
import numpy as np

# Geometry of the Maps sidebar at the 1280x900 recording size.
SIDEBAR_X0, SIDEBAR_X1 = 96, 440      # horizontal extent of the review column
STAR_X0, STAR_X1 = 98, 130            # where the first star of a review lives
LIST_TOP = 132                        # below the sticky "Übersicht / Rezensionen / Info" header
HEADER_ABOVE, HEADER_BELOW = 74, 10   # blur rect = [ys-74, ys-10] around the star row
HOLD_FRAMES = 45                      # keep a tracked box this long (1.5 s) if its anchor vanishes
BOTTOM_FADE_FROM = 838                # px; full blur from here to the bottom edge


class Anonymizer:
    def __init__(self, cfg: dict):
        self.names = cfg.get("reviewer_names", True)
        self.account = cfg.get("account_avatar", True)
        self.account_rect = cfg.get("account_avatar_rect", [1212, 4, 62, 56])
        self.bottom = cfg.get("bottom_fade", True)
        sigma = float(cfg.get("strength", 14))
        self.sigma = sigma
        self.k = int(sigma * 6) | 1   # odd kernel size
        self.reset()

    def reset(self):
        """Call at the start of every clip (forgets held boxes)."""
        self._held, self._held_age = [], 0

    # -- building blocks -------------------------------------------------
    def _blur_rect(self, img, x, y, w, h):
        H, W = img.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        roi = img[y0:y1, x0:x1]
        img[y0:y1, x0:x1] = cv2.GaussianBlur(roi, (self.k, self.k), self.sigma)

    @staticmethod
    def star_rows(frame) -> list[int]:
        """y-centres of the star row of every review visible in the sidebar.

        We look for the *first* star of a review: a small, square-ish, yellow blob at
        x ~ 100..125. Colour limits are loose because the sidebar sometimes fades/washes
        out (pale stars); size + aspect rules reject the yellow bits of photo avatars.
        """
        roi = frame[LIST_TOP:, STAR_X0:STAR_X1]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, (12, 55, 170), (36, 255, 255))
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        ys = []
        for i in range(1, n):
            x, y, w, h, a = stats[i]
            if 9 <= w <= 18 and 7 <= h <= 18 and abs(w - h) <= 6 and 40 <= a <= 160:
                ys.append(int(LIST_TOP + y + h // 2))
        return sorted(ys)

    @staticmethod
    def filled_stars(frame, ys) -> int:
        """How many yellow (filled) stars sit on the star row at y=ys."""
        band = frame[max(0, ys - 7):ys + 8, STAR_X0:STAR_X0 + 130]
        hsv = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, (12, 55, 170), (36, 255, 255))
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        return sum(1 for i in range(1, n) if stats[i][2] >= 7 and stats[i][3] >= 7 and stats[i][4] >= 30)

    def tracked_boxes(self, frame, rows, follow):
        """Absolute [x, y, w, h] boxes for `follow` entries: {stars: N, rect: [x, dy, w, h]}.
        dy is relative to the star row of any review with exactly N filled stars."""
        boxes = []
        for ys in rows:
            n = None
            for f in follow:
                if n is None:
                    n = self.filled_stars(frame, ys)
                if n == f["stars"]:
                    x, dy, w, h = f["rect"]
                    boxes.append([x, ys + dy, w, h])
        return boxes

    # -- public ----------------------------------------------------------
    def process(self, frame, review_scene: bool, extra_rects=(), follow=()):
        """Returns the frame with sensitive regions blurred (in place)."""
        if self.account:
            self._blur_rect(frame, *self.account_rect)

        rows = self.star_rows(frame) if review_scene else []
        if review_scene and self.names:
            for ys in rows:
                y0 = max(LIST_TOP, ys - HEADER_ABOVE)
                self._blur_rect(frame, SIDEBAR_X0, y0, SIDEBAR_X1 - SIDEBAR_X0, ys - HEADER_BELOW - y0)

        # bottom strip only while a review list is on screen (not on search / place-card frames)
        if rows and self.bottom:
            H = frame.shape[0]
            band = frame[BOTTOM_FADE_FROM - 30:H, SIDEBAR_X0:SIDEBAR_X1]
            blurred = cv2.GaussianBlur(band, (self.k, self.k), self.sigma)
            # 0 -> 1 ramp over the first 30 rows, then solid
            a = np.clip((np.arange(band.shape[0]) - 0) / 30.0, 0, 1).astype(np.float32)[:, None, None]
            frame[BOTTOM_FADE_FROM - 30:H, SIDEBAR_X0:SIDEBAR_X1] = (
                band * (1 - a) + blurred * a).astype(np.uint8)

        if follow:
            boxes = self.tracked_boxes(frame, rows, follow) if rows else []
            if boxes:
                self._held, self._held_age = boxes, 0
            elif self._held and self._held_age < HOLD_FRAMES:
                boxes = self._held          # anchor hidden (e.g. search dropdown): keep last box
                self._held_age += 1
            for r in boxes:
                self._blur_rect(frame, *r)
        for r in extra_rects:
            self._blur_rect(frame, *r)
        return frame
