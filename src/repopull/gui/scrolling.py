"""Wheel scrolling with row-based distances and a short glide."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
)
from PySide6.QtGui import QHideEvent, QKeyEvent, QWheelEvent
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QWidget


@dataclass(frozen=True, slots=True)
class WheelScrollPolicy:
    """How a list turns wheel input into motion.

    `rows_per_notch` is the scroll distance of one ordinary wheel detent
    (angleDelta 120), and `glide_ms` is the easing time; 0 moves immediately.
    These are the only tuning points. Keeping the amount in rows, rather than
    pixels or raw Qt wheel steps, lets a row-height change stay local to the
    geometry constants.
    """

    rows_per_notch: float = 1.0
    glide_ms: int = 140

    def __post_init__(self) -> None:
        if self.rows_per_notch <= 0:
            raise ValueError("rows_per_notch must be positive")
        if self.glide_ms < 0:
            raise ValueError("glide_ms cannot be negative")


DEFAULT_WHEEL_SCROLL = WheelScrollPolicy()


class SmoothListWidget(QListWidget):
    """A list whose wheel moves whole rows and eases to its target.

    Touchpads report `pixelDelta`; that input is already fine-grained, so it is
    applied immediately. Wheel events without a pixel delta use `angleDelta`
    and the row-based policy. The default Qt wheel path is deliberately not
    called, because it would apply its own step-based distance on top.

    Scrollbar drags, keyboard scrolling, range changes, and hiding the list
    cancel a glide and resynchronize the target, so the animation can never
    fight an explicit scroll or keep moving behind another page.
    """

    def __init__(
        self,
        *,
        row_height: int,
        row_spacing: int,
        policy: WheelScrollPolicy = DEFAULT_WHEEL_SCROLL,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        if row_height <= 0:
            raise ValueError("row_height must be positive")
        if row_spacing < 0:
            raise ValueError("row_spacing cannot be negative")
        self._row_pitch = row_height + row_spacing
        self._policy = policy
        self._position = 0.0
        self._target = 0.0
        self._applying_position = False

        self.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        self.setSpacing(row_spacing)

        self._animation = QPropertyAnimation(self, b"scrollPosition", self)
        self._animation.setDuration(policy.glide_ms)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.finished.connect(self._finish_glide)

        bar = self.verticalScrollBar()
        bar.sliderPressed.connect(self.stop_glide)
        bar.actionTriggered.connect(self._manual_scroll)
        bar.rangeChanged.connect(self._range_changed)
        bar.valueChanged.connect(self._bar_value_changed)

    def wheelEvent(self, event: QWheelEvent) -> None:
        pixel_delta = event.pixelDelta().y()
        if pixel_delta:
            bar = self.verticalScrollBar()
            self._jump_to(bar.value() - pixel_delta)
        else:
            angle_delta = event.angleDelta().y()
            if angle_delta:
                self._move_by_angle(angle_delta)
        event.accept()

    def stop_glide(self) -> None:
        """Stop any glide and make the current position the new target."""
        self._animation.stop()
        self._position = float(self.verticalScrollBar().value())
        self._target = self._position

    def _move_by_angle(self, angle_delta: int) -> None:
        pixels = (
            -angle_delta
            / 120.0
            * self._policy.rows_per_notch
            * self._row_pitch
        )
        bar = self.verticalScrollBar()
        self._target = min(
            max(self._target + pixels, float(bar.minimum())),
            float(bar.maximum()),
        )
        self._glide_to_target()

    def _glide_to_target(self) -> None:
        if self._target == self._position:
            self._animation.stop()
            return
        if self._policy.glide_ms == 0 or not self.isVisible():
            self._animation.stop()
            self._set_scroll_position(self._target)
            return
        self._animation.stop()
        self._animation.setStartValue(self._position)
        self._animation.setEndValue(self._target)
        self._animation.start()

    def _finish_glide(self) -> None:
        self._set_scroll_position(self._target)

    def _jump_to(self, value: int) -> None:
        bar = self.verticalScrollBar()
        value = min(max(value, bar.minimum()), bar.maximum())
        self._animation.stop()
        self._set_scroll_position(float(value))
        self._target = float(bar.value())

    def _manual_scroll(self, action: int) -> None:
        del action
        self.stop_glide()

    def _range_changed(self, minimum: int, maximum: int) -> None:
        del minimum, maximum
        self.stop_glide()

    def _bar_value_changed(self, value: int) -> None:
        if self._applying_position:
            return
        self._animation.stop()
        self._position = float(value)
        self._target = self._position

    def _get_scroll_position(self) -> float:
        return self._position

    def _set_scroll_position(self, position: float) -> None:
        self._position = position
        self._applying_position = True
        try:
            self.verticalScrollBar().setValue(round(position))
        finally:
            self._applying_position = False

    scrollPosition = Property(
        float, _get_scroll_position, _set_scroll_position
    )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        self.stop_glide()
        super().keyPressEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:
        self.stop_glide()
        super().hideEvent(event)
