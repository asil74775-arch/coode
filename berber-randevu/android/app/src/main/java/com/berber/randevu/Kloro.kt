package com.berber.randevu

import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/* Kloro — açık tema. Düz yeşilimsi zemin, üstünde süzülen cam katmanlar,
   tek vurgu yeşil, basınca jöle gibi esneyen öğeler. */
object K {
    val accent = Color(0xFF16A34A)
    val accentHi = Color(0xFF4ADE80)
    val accentDeep = Color(0xFF166534)
    val ink = Color(0xFF14532D)
    val onAccent = Color.White
    val bg = Color(0xFFEAF5EE)
    val text = Color(0xFF0F1F16)
    val text2 = Color(0xFF3D5446)
    val muted = Color(0xFF587061)
    val danger = Color(0xFFDC2626)
    val edge = Color.White.copy(alpha = .75f)
    val edgeLow = Color.White.copy(alpha = .18f)
    val line = muted.copy(alpha = .18f)
    val soft = accent.copy(alpha = .20f)

    val r = 20.dp
    val rLg = 28.dp
    val rXl = 36.dp

    @OptIn(androidx.compose.ui.text.ExperimentalTextApi::class)
    private fun outfit(w: Int) = Font(R.font.outfit, FontWeight(w), variationSettings = FontVariation.Settings(FontVariation.weight(w)))
    @OptIn(androidx.compose.ui.text.ExperimentalTextApi::class)
    private fun inter(w: Int) = Font(R.font.inter, FontWeight(w), variationSettings = FontVariation.Settings(FontVariation.weight(w)))
    val display = FontFamily(outfit(500), outfit(600), outfit(700))
    val body = FontFamily(inter(400), inter(500), inter(600))

    /** Damla degradesi: sol üstten aydınlanan yeşil. */
    val drop = Brush.radialGradient(
        0f to accentHi, .46f to accent, 1f to accentDeep,
        center = Offset(0.28f * 400, 0.12f * 400), radius = 520f,
    )
}

private val scheme = lightColorScheme(
    primary = K.accent, onPrimary = K.onAccent,
    primaryContainer = K.soft, onPrimaryContainer = K.ink,
    secondary = K.accentDeep, tertiary = K.accentHi,
    background = K.bg, onBackground = K.text,
    surface = Color(0xFFF4FAF6), onSurface = K.text,
    surfaceVariant = Color.White.copy(alpha = .55f), onSurfaceVariant = K.text2,
    surfaceContainerLow = Color.White.copy(alpha = .4f),
    surfaceContainerHigh = Color(0xFFF7FBF8),
    outline = K.muted, outlineVariant = K.line, error = K.danger,
)

@Composable
fun KloroTheme(content: @Composable () -> Unit) {
    val base = Typography()
    val t = Typography(
        displaySmall = base.displaySmall.copy(fontFamily = K.display, fontWeight = FontWeight.Bold, letterSpacing = (-0.6).sp),
        headlineMedium = base.headlineMedium.copy(fontFamily = K.display, fontWeight = FontWeight.Bold, letterSpacing = (-0.5).sp),
        headlineSmall = base.headlineSmall.copy(fontFamily = K.display, fontWeight = FontWeight.SemiBold, letterSpacing = (-0.4).sp),
        titleLarge = base.titleLarge.copy(fontFamily = K.display, fontWeight = FontWeight.SemiBold, letterSpacing = (-0.3).sp),
        titleMedium = base.titleMedium.copy(fontFamily = K.body, fontWeight = FontWeight.SemiBold),
        titleSmall = base.titleSmall.copy(fontFamily = K.body, fontWeight = FontWeight.SemiBold),
        bodyLarge = base.bodyLarge.copy(fontFamily = K.body),
        bodyMedium = base.bodyMedium.copy(fontFamily = K.body),
        bodySmall = base.bodySmall.copy(fontFamily = K.body),
        labelLarge = base.labelLarge.copy(fontFamily = K.body, fontWeight = FontWeight.Medium),
        labelMedium = base.labelMedium.copy(fontFamily = K.body, fontWeight = FontWeight.Medium),
        labelSmall = base.labelSmall.copy(fontFamily = K.body, fontWeight = FontWeight.SemiBold),
    )
    MaterialTheme(colorScheme = scheme, typography = t, content = content)
}

/** Sayfa zemini: düz yeşilimsi, iki yumuşak ışık lekesi. */
fun Modifier.kloroBackground() = this
    .background(K.bg)
    .drawBehind {
        drawCircle(Brush.radialGradient(listOf(K.accentHi.copy(alpha = .22f), Color.Transparent),
            center = Offset(size.width * .9f, -size.height * .05f), radius = size.width * 1.1f),
            radius = size.width * 1.1f, center = Offset(size.width * .9f, -size.height * .05f))
        drawCircle(Brush.radialGradient(listOf(K.accent.copy(alpha = .10f), Color.Transparent),
            center = Offset(-size.width * .1f, size.height * .45f), radius = size.width * .9f),
            radius = size.width * .9f, center = Offset(-size.width * .1f, size.height * .45f))
    }

enum class Glass(val a: Float, val elev: Dp) { Thin(.38f, 0.dp), Normal(.55f, 10.dp), Thick(.78f, 14.dp) }

/** Cam katman: yarı saydam beyaz, sol üstü parlak kırılan kenar, yumuşak gölge. */
fun Modifier.glass(shape: Shape = RoundedCornerShape(K.r), level: Glass = Glass.Normal) = this
    .then(if (level.elev > 0.dp) Modifier.shadow(level.elev, shape, ambientColor = K.text.copy(alpha = .10f),
        spotColor = K.text.copy(alpha = .16f)) else Modifier)
    .clip(shape)
    .background(Color.White.copy(alpha = level.a))
    .border(1.dp, Brush.linearGradient(0f to K.edge, .35f to Color.Transparent, .65f to Color.Transparent, 1f to K.edgeLow), shape)

/** Basınca jöle gibi esneme. */
@Composable
fun Modifier.jelly(source: MutableInteractionSource): Modifier {
    val pressed by source.collectIsPressedAsState()
    val sx by animateFloatAsState(if (pressed) .94f else 1f, spring(dampingRatio = .45f, stiffness = Spring.StiffnessMedium), label = "sx")
    val sy by animateFloatAsState(if (pressed) .90f else 1f, spring(dampingRatio = .45f, stiffness = Spring.StiffnessMedium), label = "sy")
    return graphicsLayer { scaleX = sx; scaleY = sy }
}

/** Tıklanabilir cam kart (jöle basışlı). */
@Composable
fun GlassCard(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    level: Glass = Glass.Normal,
    shape: Shape = RoundedCornerShape(K.r),
    content: @Composable RowScope.() -> Unit,
) {
    val src = remember { MutableInteractionSource() }
    Row(
        modifier.jelly(src).glass(shape, level).clickable(src, ripple(color = K.accent), onClick = onClick),
        verticalAlignment = Alignment.CenterVertically, content = content,
    )
}

/** Kloro damlası: ekranda tek birincil eylem. */
@Composable
fun DropButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, icon: ImageVector? = null, enabled: Boolean = true) {
    val src = remember { MutableInteractionSource() }
    val shape = CircleShape
    Row(
        modifier
            .jelly(src)
            .graphicsLayer { alpha = if (enabled) 1f else .45f }
            .shadow(if (enabled) 12.dp else 0.dp, shape, spotColor = K.accent, ambientColor = K.accent)
            .clip(shape)
            .background(K.drop)
            .drawBehind {
                drawOval(Brush.radialGradient(listOf(Color.White.copy(alpha = .5f), Color.Transparent),
                    center = Offset(size.width * .35f, size.height * .25f), radius = size.height * .6f),
                    topLeft = Offset(size.width * .14f, size.height * .06f), size = androidx.compose.ui.geometry.Size(size.width * .42f, size.height * .4f))
            }
            .border(1.dp, Brush.verticalGradient(listOf(Color.White.copy(alpha = .6f), Color.Transparent)), shape)
            .clickable(src, ripple(color = Color.White), enabled = enabled, onClick = onClick)
            .heightIn(min = 50.dp)
            .padding(horizontal = 22.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) { Icon(icon, null, tint = K.onAccent, modifier = Modifier.size(20.dp)); Spacer(Modifier.width(8.dp)) }
        Text(text, color = K.onAccent, fontFamily = K.body, fontWeight = FontWeight.SemiBold, fontSize = 16.sp)
    }
}

/** Cam hap buton. */
@Composable
fun GlassButton(
    text: String?, onClick: () -> Unit, modifier: Modifier = Modifier, icon: ImageVector? = null,
    tint: Color = K.text, enabled: Boolean = true,
) {
    val src = remember { MutableInteractionSource() }
    Row(
        modifier.jelly(src).graphicsLayer { alpha = if (enabled) 1f else .45f }
            .glass(CircleShape, Glass.Thick)
            .clickable(src, ripple(color = K.accent), enabled = enabled, onClick = onClick)
            .heightIn(min = 44.dp)
            .then(if (text == null) Modifier.size(44.dp) else Modifier.padding(horizontal = 18.dp)),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) Icon(icon, text, tint = tint, modifier = Modifier.size(20.dp))
        if (icon != null && text != null) Spacer(Modifier.width(8.dp))
        if (text != null) Text(text, color = tint, fontFamily = K.body, fontWeight = FontWeight.Medium, fontSize = 15.sp, maxLines = 1)
    }
}

/** Seçilebilir çip. */
@Composable
fun KChip(label: String, selected: Boolean, onClick: () -> Unit, trailing: String? = null) {
    val src = remember { MutableInteractionSource() }
    Row(
        Modifier.jelly(src)
            .clip(CircleShape)
            .background(if (selected) Color(0xFFCDEBD7) else Color.White.copy(alpha = .5f))
            .border(1.dp, if (selected) K.accent.copy(alpha = .35f) else K.edge, CircleShape)
            .clickable(src, ripple(color = K.accent), onClick = onClick)
            .heightIn(min = 38.dp).padding(horizontal = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, color = if (selected) K.ink else K.text2, fontFamily = K.body,
            fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium, fontSize = 14.sp)
        if (trailing != null) {
            Spacer(Modifier.width(6.dp))
            Text(trailing, color = if (selected) K.ink else K.muted, fontSize = 12.sp, fontFamily = FontFamily.Monospace)
        }
    }
}

/** Hap biçimli girdi alanı; odaklanınca yeşil hale. */
@Composable
fun KField(
    value: String, onChange: (String) -> Unit, placeholder: String,
    modifier: Modifier = Modifier, icon: ImageVector? = null, keyboard: KeyboardOptions = KeyboardOptions.Default,
    suffix: String? = null, align: TextAlign = TextAlign.Start, singleLine: Boolean = true, minLines: Int = 1,
) {
    var focused by remember { mutableStateOf(false) }
    val shape = if (singleLine) CircleShape else RoundedCornerShape(22.dp)
    BasicTextField(
        value, onChange,
        modifier = modifier.onFocusChanged2 { focused = it },
        singleLine = singleLine, minLines = minLines,
        keyboardOptions = keyboard,
        textStyle = TextStyle(color = K.text, fontFamily = K.body, fontSize = 16.sp, textAlign = align),
        cursorBrush = SolidColor(K.accent),
        decorationBox = { inner ->
            Row(
                Modifier.fillMaxWidth()
                    .then(if (focused) Modifier.border(4.dp, K.accent.copy(alpha = .18f), shape) else Modifier)
                    .padding(if (focused) 2.dp else 0.dp)
                    .clip(shape)
                    .background(Color.White.copy(alpha = .5f))
                    .border(if (focused) 1.5.dp else 1.dp, if (focused) K.accent else K.edge, shape)
                    .heightIn(min = 48.dp)
                    .padding(horizontal = 16.dp, vertical = if (singleLine) 0.dp else 12.dp),
                verticalAlignment = if (singleLine) Alignment.CenterVertically else Alignment.Top,
            ) {
                if (icon != null) { Icon(icon, null, tint = K.muted, modifier = Modifier.size(20.dp)); Spacer(Modifier.width(10.dp)) }
                Box(Modifier.weight(1f), contentAlignment = if (align == TextAlign.End) Alignment.CenterEnd else Alignment.CenterStart) {
                    if (value.isEmpty()) Text(placeholder, color = K.muted, fontFamily = K.body, fontSize = 16.sp, textAlign = align)
                    inner()
                }
                if (suffix != null) { Spacer(Modifier.width(6.dp)); Text(suffix, color = K.muted) }
            }
        },
    )
}

private fun Modifier.onFocusChanged2(cb: (Boolean) -> Unit) =
    this.then(Modifier.onFocusChanged { cb(it.isFocused) })

/** Bölüm başlığı: küçük, büyük harf, soluk. */
@Composable
fun SecTitle(text: String, modifier: Modifier = Modifier, trailing: (@Composable () -> Unit)? = null) {
    Row(modifier.fillMaxWidth().padding(top = 18.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(text.uppercase(TR), color = K.muted, fontFamily = K.body, fontWeight = FontWeight.SemiBold,
            fontSize = 12.5.sp, letterSpacing = .7.sp, modifier = Modifier.weight(1f))
        trailing?.invoke()
    }
}

/** Rozet: yumuşak yeşil hap. */
@Composable
fun Badge(text: String) {
    Text(text, color = K.ink, fontFamily = K.body, fontWeight = FontWeight.SemiBold, fontSize = 13.sp,
        modifier = Modifier.clip(CircleShape).background(K.accent.copy(alpha = .18f)).padding(horizontal = 10.dp, vertical = 3.dp))
}

/** Cam tüp ilerleme çubuğu. */
@Composable
fun Tube(fraction: Float, modifier: Modifier = Modifier) {
    Box(modifier.fillMaxWidth().height(12.dp).clip(CircleShape).background(Color.White.copy(alpha = .45f))
        .border(1.dp, K.edgeLow, CircleShape)) {
        if (fraction > 0f) Box(Modifier.fillMaxHeight().fillMaxWidth(fraction.coerceIn(0f, 1f)).clip(CircleShape)
            .background(Brush.verticalGradient(listOf(K.accentHi, K.accent, K.accentDeep))))
    }
}
