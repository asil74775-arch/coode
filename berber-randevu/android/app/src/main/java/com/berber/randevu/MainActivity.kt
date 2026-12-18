package com.berber.randevu

import android.Manifest
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material.icons.outlined.Group
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color

class MainActivity : ComponentActivity() {
    private val askNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) {}

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Repo.init(this)
        Reminders.ensureChannel(this)
        Reminders.resync(this)
        if (Build.VERSION.SDK_INT >= 33) askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
        enableEdgeToEdge()
        setContent { BerberTheme { BerberApp() } }
    }
}

private val Light = lightColorScheme(
    primary = Color(0xFF1F4FB8),
    onPrimary = Color.White,
    primaryContainer = Color(0xFFDCE5FF),
    onPrimaryContainer = Color(0xFF0B1E4D),
    secondary = Color(0xFFC62828),
    tertiary = Color(0xFFB8902A),
)
private val Dark = darkColorScheme(
    primary = Color(0xFF9DB7FF),
    onPrimary = Color(0xFF0B1E4D),
    primaryContainer = Color(0xFF233E85),
    onPrimaryContainer = Color(0xFFDCE5FF),
    secondary = Color(0xFFFF8A80),
    tertiary = Color(0xFFE2C46B),
)

@Composable
fun BerberTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) Dark else Light, content = content)
}

@Composable
fun BerberApp() {
    var tab by rememberSaveable { mutableIntStateOf(0) }
    Scaffold(
        bottomBar = {
            NavigationBar {
                NavigationBarItem(tab == 0, { tab = 0 },
                    icon = { Icon(Icons.Outlined.CalendarMonth, null) }, label = { Text("Randevular") })
                NavigationBarItem(tab == 1, { tab = 1 },
                    icon = { Icon(Icons.Outlined.Group, null) }, label = { Text("Müşteriler") })
                NavigationBarItem(tab == 2, { tab = 2 },
                    icon = { Icon(Icons.Outlined.Settings, null) }, label = { Text("Ayarlar") })
            }
        }
    ) { pad ->
        val m = Modifier.padding(pad)
        when (tab) {
            0 -> DayScreen(m)
            1 -> ClientsScreen(m)
            else -> SettingsScreen(m)
        }
    }
}
