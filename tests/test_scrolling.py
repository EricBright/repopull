"""Offscreen tests for row-based wheel scrolling."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    import PySide6  # noqa: F401
except ImportError:  # pragma: no cover - exercised only without the dependency
    HAVE_PYSIDE = False
else:
    HAVE_PYSIDE = True

if HAVE_PYSIDE:
    from PySide6.QtCore import QPoint, QPointF, QSize, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QListWidgetItem

    from repopull.gui.rows import ROW_HEIGHT, ROW_PITCH, ROW_SPACING
    from repopull.gui.scrolling import SmoothListWidget, WheelScrollPolicy


if HAVE_PYSIDE:

    class ScrollingTests(unittest.TestCase):
        @classmethod
        def setUpClass(cls) -> None:
            cls.app = QApplication.instance() or QApplication(
                ["repopull-scrolling-test"]
            )

        def _list(
            self,
            policy: WheelScrollPolicy | None = None,
            *,
            count: int = 100,
        ) -> SmoothListWidget:
            widget = SmoothListWidget(
                row_height=ROW_HEIGHT,
                row_spacing=ROW_SPACING,
                policy=policy or WheelScrollPolicy(glide_ms=0),
            )
            for _ in range(count):
                item = QListWidgetItem()
                item.setSizeHint(QSize(0, ROW_HEIGHT))
                widget.addItem(item)
            widget.resize(500, 600)
            widget.show()
            self.app.processEvents()
            self.addCleanup(widget.close)
            return widget

        def _wheel(
            self,
            widget: SmoothListWidget,
            *,
            angle: int = 0,
            pixel: int = 0,
        ) -> None:
            event = QWheelEvent(
                QPointF(10, 10),
                QPointF(widget.viewport().mapToGlobal(QPoint(10, 10))),
                QPoint(0, pixel),
                QPoint(0, angle),
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.NoScrollPhase,
                False,
            )
            QApplication.sendEvent(widget.viewport(), event)
            self.app.processEvents()

        def test_policy_rejects_invalid_tuning(self) -> None:
            with self.assertRaises(ValueError):
                WheelScrollPolicy(rows_per_notch=0)
            with self.assertRaises(ValueError):
                WheelScrollPolicy(glide_ms=-1)

        def test_one_notch_glides_one_row_pitch(self) -> None:
            widget = self._list(WheelScrollPolicy(glide_ms=60))
            bar = widget.verticalScrollBar()
            self.assertEqual(bar.value(), 0)

            self._wheel(widget, angle=-120)
            self.assertLess(bar.value(), ROW_PITCH)
            QTest.qWait(120)

            self.assertEqual(bar.value(), ROW_PITCH)

        def test_high_resolution_angles_accumulate(self) -> None:
            widget = self._list()
            bar = widget.verticalScrollBar()

            # Each event is 1/120 of a row. Dropping the fractional target
            # between events would leave the bar at 30 instead of about 16.
            for _ in range(30):
                self._wheel(widget, angle=-1)

            self.assertEqual(bar.value(), round(30 * ROW_PITCH / 120))

        def test_quick_notches_retarget_from_the_current_position(self) -> None:
            widget = self._list(WheelScrollPolicy(glide_ms=120))
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=-120)
            QTest.qWait(20)
            self._wheel(widget, angle=-120)
            self.assertLess(bar.value(), 2 * ROW_PITCH)
            QTest.qWait(180)

            self.assertEqual(bar.value(), 2 * ROW_PITCH)

        def test_opposing_notches_cancel(self) -> None:
            widget = self._list(WheelScrollPolicy(glide_ms=40))
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=-120)
            self._wheel(widget, angle=120)
            QTest.qWait(80)

            self.assertEqual(bar.value(), 0)

        def test_pixel_delta_takes_precedence_over_angle_delta(self) -> None:
            widget = self._list()
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=-120, pixel=-23)
            self.assertEqual(bar.value(), 23)

            self._wheel(widget, angle=-120)
            self.assertEqual(bar.value(), 23 + ROW_PITCH)

        def test_scroll_is_clamped_at_both_ends(self) -> None:
            widget = self._list()
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=120)
            self.assertEqual(bar.value(), 0)
            for _ in range(200):
                self._wheel(widget, angle=-120)
            self.assertEqual(bar.value(), bar.maximum())
            self._wheel(widget, angle=-120)
            self.assertEqual(bar.value(), bar.maximum())

        def test_external_scroll_cancels_a_glide(self) -> None:
            widget = self._list(WheelScrollPolicy(glide_ms=120))
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=-120)
            QTest.qWait(10)
            bar.setValue(300)
            self.app.processEvents()
            QTest.qWait(160)

            self.assertEqual(bar.value(), 300)

        def test_keyboard_scroll_cancels_a_glide(self) -> None:
            widget = self._list(WheelScrollPolicy(glide_ms=120))
            widget.setFocus()
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=-120)
            QTest.qWait(10)
            QTest.keyClick(widget, Qt.Key.Key_PageDown)
            QTest.qWait(160)

            self.assertEqual(bar.value(), 0)

        def test_range_change_cancels_a_glide(self) -> None:
            widget = self._list(WheelScrollPolicy(glide_ms=120))
            bar = widget.verticalScrollBar()

            self._wheel(widget, angle=-120)
            QTest.qWait(10)
            widget.clear()
            QTest.qWait(160)

            self.assertEqual(bar.maximum(), 0)
            self.assertEqual(bar.value(), 0)


if __name__ == "__main__":
    unittest.main()
