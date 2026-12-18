package com.berber.randevu

import android.Manifest
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material.icons.outlined.Group
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

class MainActivity : ComponentActivity() {
    private val askNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) {}

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Repo.init(this)
        Reminders.ensureChannel(this)
        Reminders.resync(this)
        if (Build.VERSION.SDK_INT >= 33) askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
        enableEdgeToEdge(
            statusBarStyle = androidx.activity.SystemBarStyle.light(android.graphics.Color.TRANSPARENT, android.graphics.Color.TRANSPARENT),
            navigationBarStyle = androidx.activity.SystemBarStyle.light(android.graphics.Color.TRANSPARENT, android.graphics.Color.TRANSPARENT),
        )
        setContent { KloroTheme { BerberApp() } }
    }
}

@Composable
fun BerberApp() {
    var tab by rememberSaveable { mutableIntStateOf(0) }
    Box(Modifier.fillMaxSize().kloroBackground()) {
        Box(Modifier.fillMaxSize().statusBarsPadding()) {
            when (tab) {
                0 -> DayScreen()
                1 -> ClientsScreen()
                else -> SettingsScreen()
            }
        }
        Dock(tab, { tab = it }, Modifier.align(Alignment.BottomCenter).navigationBarsPadding().padding(bottom = 14.dp))
    }
}

/** Yüzen dok: cam hap içinde üç bölüm. */
@Composable
private fun Dock(tab: Int, onTab: (Int) -> Unit, modifier: Modifier = Modifier) {
    val items = listOf(
        Triple("Randevular", Icons.Outlined.CalendarMonth, 0),
        Triple("Müşteriler", Icons.Outlined.Group, 1),
        Triple("Ayarlar", Icons.Outlined.Settings, 2),
    )
    Row(modifier.glass(CircleShape, Glass.Thick).padding(6.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        items.forEach { (label, icon, i) ->
            val sel = tab == i
            val src = remember { MutableInteractionSource() }
            val bg by animateColorAsState(if (sel) K.soft else Color.Transparent, label = "dock")
            Column(
                Modifier.jelly(src).clip(CircleShape).background(bg)
                    .clickable(src, ripple(color = K.accent)) { onTab(i) }
                    .size(width = 84.dp, height = 54.dp),
                horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
            ) {
                Icon(icon, null, tint = if (sel) K.ink else K.text2, modifier = Modifier.size(22.dp))
                Text(label, color = if (sel) K.ink else K.text2, fontFamily = K.body, fontWeight = FontWeight.Medium, fontSize = 11.sp)
            }
        }
    }
}
