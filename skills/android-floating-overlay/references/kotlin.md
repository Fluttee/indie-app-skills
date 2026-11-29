# Kotlin snippets

Checked on 2026-11-06 (Samsung, Android 13). `<Overlay>` and `R.layout.<overlay_layout>` are placeholders.

## Window parameters

```kotlin
private fun overlay(flags: Int) = WindowManager.LayoutParams(
    WindowManager.LayoutParams.WRAP_CONTENT,
    WindowManager.LayoutParams.WRAP_CONTENT,
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
        WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
    } else {
        @Suppress("DEPRECATION")
        WindowManager.LayoutParams.TYPE_PHONE
    },
    flags, // FLAG_NOT_FOCUSABLE; add FLAG_NOT_TOUCHABLE for a drop target
    PixelFormat.TRANSLUCENT,
).apply { gravity = Gravity.TOP or Gravity.START }
```

Add it with `windows.addView(view, params)` inside `try/catch (RuntimeException)`: the permission can be taken back between the check and the call.

## Movable area

```kotlin
private fun area(): Point {
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        val metrics = windows.currentWindowMetrics
        val insets = metrics.windowInsets
            .getInsetsIgnoringVisibility(WindowInsets.Type.systemBars())
        return Point(
            metrics.bounds.width() - insets.left - insets.right,
            metrics.bounds.height() - insets.top - insets.bottom,
        )
    }
    val metrics = context.resources.displayMetrics
    return Point(metrics.widthPixels, metrics.heightPixels - (24 * density).toInt())
}
```

## Side with a gap, and snap

```kotlin
private fun sideX(right: Boolean, width: Int, area: Point): Int {
    val edge = (EDGE_DP * density).toInt()
    return if (right) area.x - width - edge else edge
}

private fun settle(view: View) {
    val area = area()
    val right = params.x + view.width / 2 > area.x / 2
    snap?.cancel()
    snap = ValueAnimator.ofInt(params.x, sideX(right, view.width, area)).apply {
        duration = 180
        addUpdateListener {
            params.x = it.animatedValue as Int
            windows.updateViewLayout(view, params)
        }
        start()
    }
}
```

## Tap or drag on the same button

```kotlin
override fun onTouch(button: View, event: MotionEvent): Boolean {
    when (event.actionMasked) {
        MotionEvent.ACTION_DOWN -> { snap?.cancel(); down = event.raw(); start = params.pos(); dragging = false }
        MotionEvent.ACTION_MOVE -> {
            val dx = event.rawX - down.x; val dy = event.rawY - down.y
            if (!dragging && hypot(dx, dy) > touchSlop) { dragging = true; showTarget() }
            if (dragging) { params.x = start.x + dx.toInt(); params.y = start.y + dy.toInt(); update(bar) }
        }
        MotionEvent.ACTION_UP -> when {
            !dragging -> button.performClick()
            overTarget() -> { hideTarget(); turnOff() }
            else -> { hideTarget(); settle(bar) }
        }
        MotionEvent.ACTION_CANCEL -> if (dragging) { hideTarget(); settle(bar) }
    }
    return true
}
```

`raw()`, `pos()`, `update`, `showTarget`, `overTarget` and `turnOff` are the app's own helpers; the shape is what matters.

## Drop target that can grow

```xml
<!-- Outer: room for the scale, not clipped. -->
<FrameLayout
    android:layout_width="wrap_content"
    android:layout_height="wrap_content"
    android:clipToPadding="false"
    android:padding="8dp">
    <FrameLayout
        android:id="@+id/<target_circle>"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:background="@drawable/<oval>"
        android:padding="16dp">
        <ImageView android:layout_width="24dp" android:layout_height="24dp" ... />
    </FrameLayout>
</FrameLayout>
```

Scale `<target_circle>` (1.25 fits in the 8dp), not the outer view.

## Service channels

```kotlin
// One per feature that can be muted on its own.
createChannel(MAIN_CHANNEL_ID, R.string.<main_channel>)
createChannel(OVERLAY_CHANNEL_ID, R.string.<overlay_channel>)

// The overlay-only notification:
Notification.Builder(this, OVERLAY_CHANNEL_ID) ...
```

## Panel that closes on an outside touch

```kotlin
val frame = object : FrameLayout(context) {
    override fun dispatchTouchEvent(event: MotionEvent): Boolean {
        if (event.actionMasked == MotionEvent.ACTION_OUTSIDE) {
            close()
            return true
        }
        return super.dispatchTouchEvent(event)
    }
}
frame.addView(content)
val params = WindowManager.LayoutParams(
    width, WindowManager.LayoutParams.WRAP_CONTENT,
    WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
        WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH,
    PixelFormat.TRANSLUCENT,
)
```

## Bubble tap that toggles the panel

```kotlin
private var panelClosedAt = 0L   // set in the panel's onClosed: SystemClock.uptimeMillis()
private var touchedAt = 0L       // set on the bubble's ACTION_DOWN: event.eventTime

fun toggle() {
    if (panel != null) { panel?.close(); return }
    // This tap's outside touch just closed it: do not open it again.
    if (panelClosedAt >= touchedAt && SystemClock.uptimeMillis() - touchedAt < 1000L) return
    openPanel()
}
```
