package com.phanthong.autoredial

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.CountDownTimer
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.telephony.PhoneStateListener
import android.telephony.TelephonyCallback
import android.telephony.TelephonyManager
import android.text.format.DateFormat
import android.view.View
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.phanthong.autoredial.databinding.ActivityMainBinding
import java.util.Date
import java.util.concurrent.Executor

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var prefs: android.content.SharedPreferences
    private lateinit var telephonyManager: TelephonyManager

    private var autoRedialEnabled = false
    private var sessionTries = 0
    private var totalTries = 0
    private var redialDelaySec = 5
    private var minConnectedSec = 15
    private var maxTries = 0

    private var lastCallStartedAt = 0L
    private var lastObservedState = TelephonyManager.CALL_STATE_IDLE
    private var pendingRedial: Runnable? = null
    private val mainHandler = Handler(Looper.getMainLooper())
    private var countdownTimer: CountDownTimer? = null

    private var legacyListener: PhoneStateListener? = null
    private var modernCallback: Any? = null

    private val requestPermissions = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { results ->
        val allGranted = results.values.all { it }
        if (allGranted) {
            startCalling()
        } else {
            toast(getString(R.string.permission_required))
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        prefs = getSharedPreferences("autoredial", Context.MODE_PRIVATE)
        telephonyManager = getSystemService(TELEPHONY_SERVICE) as TelephonyManager

        loadPrefs()
        bindUi()
        registerCallStateListener()
        updateStatus(getString(R.string.status_idle))
    }

    override fun onDestroy() {
        super.onDestroy()
        unregisterCallStateListener()
        cancelPendingRedial()
        countdownTimer?.cancel()
    }

    private fun loadPrefs() {
        binding.phoneInput.setText(prefs.getString("phone", "0962499552"))
        redialDelaySec = prefs.getInt("delay", 5)
        minConnectedSec = prefs.getInt("minConnected", 15)
        maxTries = prefs.getInt("maxTries", 0)
        totalTries = prefs.getInt("totalTries", 0)
        binding.delayInput.setText(redialDelaySec.toString())
        binding.minConnectedInput.setText(minConnectedSec.toString())
        binding.maxTriesInput.setText(maxTries.toString())
        renderStats()
    }

    private fun savePrefs() {
        prefs.edit()
            .putString("phone", binding.phoneInput.text.toString())
            .putInt("delay", redialDelaySec)
            .putInt("minConnected", minConnectedSec)
            .putInt("maxTries", maxTries)
            .putInt("totalTries", totalTries)
            .apply()
    }

    private fun bindUi() {
        binding.startBtn.setOnClickListener {
            redialDelaySec = binding.delayInput.text.toString().toIntOrNull()?.coerceIn(1, 600) ?: 5
            minConnectedSec = binding.minConnectedInput.text.toString().toIntOrNull()?.coerceIn(1, 600) ?: 15
            maxTries = binding.maxTriesInput.text.toString().toIntOrNull()?.coerceAtLeast(0) ?: 0
            savePrefs()
            ensurePermissionsAndStart()
        }
        binding.stopBtn.setOnClickListener {
            stopAutoRedial(getString(R.string.status_stopped))
        }
        binding.callOnceBtn.setOnClickListener {
            autoRedialEnabled = false
            savePrefs()
            ensurePermissionsAndStart(singleShot = true)
        }
        binding.resetBtn.setOnClickListener {
            sessionTries = 0
            renderStats()
        }
    }

    private var singleShotMode = false

    private fun ensurePermissionsAndStart(singleShot: Boolean = false) {
        singleShotMode = singleShot
        val needed = mutableListOf<String>()
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CALL_PHONE)
            != PackageManager.PERMISSION_GRANTED) needed += Manifest.permission.CALL_PHONE
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.READ_PHONE_STATE)
            != PackageManager.PERMISSION_GRANTED) needed += Manifest.permission.READ_PHONE_STATE
        if (needed.isEmpty()) startCalling() else requestPermissions.launch(needed.toTypedArray())
    }

    private fun startCalling() {
        autoRedialEnabled = !singleShotMode
        val phone = binding.phoneInput.text.toString().filter { it.isDigit() || it == '+' || it == '*' || it == '#' }
        if (phone.isBlank()) {
            toast(getString(R.string.enter_phone))
            return
        }
        if (maxTries > 0 && sessionTries >= maxTries) {
            stopAutoRedial(getString(R.string.status_limit, maxTries))
            return
        }
        binding.startBtn.visibility = View.GONE
        binding.stopBtn.visibility = if (autoRedialEnabled) View.VISIBLE else View.GONE
        placeCall(phone)
    }

    private fun placeCall(phone: String) {
        sessionTries += 1
        totalTries += 1
        savePrefs()
        renderStats()
        addHistory(phone, sessionTries)
        vibrate()
        updateStatus(getString(R.string.status_calling, sessionTries))
        try {
            val intent = Intent(Intent.ACTION_CALL).apply {
                data = Uri.parse("tel:$phone")
                flags = Intent.FLAG_ACTIVITY_NEW_TASK
            }
            startActivity(intent)
        } catch (se: SecurityException) {
            toast(getString(R.string.permission_required))
            stopAutoRedial(getString(R.string.permission_required))
        } catch (e: Exception) {
            toast(e.message ?: "Error")
        }
    }

    private fun scheduleRedial() {
        cancelPendingRedial()
        if (!autoRedialEnabled) return
        if (maxTries > 0 && sessionTries >= maxTries) {
            stopAutoRedial(getString(R.string.status_limit, maxTries))
            return
        }
        var remaining = redialDelaySec
        binding.countdownText.visibility = View.VISIBLE
        binding.countdownText.text = remaining.toString()
        updateStatus(getString(R.string.status_waiting))
        countdownTimer?.cancel()
        countdownTimer = object : CountDownTimer((remaining * 1000L), 1000L) {
            override fun onTick(msLeft: Long) {
                val s = ((msLeft + 500) / 1000).toInt()
                binding.countdownText.text = s.toString()
            }
            override fun onFinish() {
                binding.countdownText.visibility = View.GONE
                if (autoRedialEnabled) {
                    val phone = binding.phoneInput.text.toString()
                    placeCall(phone)
                }
            }
        }.start()
    }

    private fun cancelPendingRedial() {
        pendingRedial?.let { mainHandler.removeCallbacks(it) }
        pendingRedial = null
        countdownTimer?.cancel()
        binding.countdownText.visibility = View.GONE
    }

    private fun stopAutoRedial(message: String) {
        autoRedialEnabled = false
        cancelPendingRedial()
        binding.startBtn.visibility = View.VISIBLE
        binding.stopBtn.visibility = View.GONE
        updateStatus(message)
    }

    private fun onCallStateChanged(state: Int) {
        when (state) {
            TelephonyManager.CALL_STATE_OFFHOOK -> {
                if (lastObservedState == TelephonyManager.CALL_STATE_IDLE) {
                    lastCallStartedAt = System.currentTimeMillis()
                }
                updateStatus(getString(R.string.status_in_call))
            }
            TelephonyManager.CALL_STATE_IDLE -> {
                if (lastObservedState == TelephonyManager.CALL_STATE_OFFHOOK) {
                    val durSec = ((System.currentTimeMillis() - lastCallStartedAt) / 1000L).toInt()
                    if (durSec >= minConnectedSec && lastCallStartedAt > 0L) {
                        markLastConnected()
                        stopAutoRedial(getString(R.string.status_connected, durSec))
                    } else if (autoRedialEnabled) {
                        bringAppToFront()
                        scheduleRedial()
                    } else {
                        updateStatus(getString(R.string.status_call_ended, durSec))
                    }
                }
            }
        }
        lastObservedState = state
    }

    private fun bringAppToFront() {
        val intent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        startActivity(intent)
    }

    private fun registerCallStateListener() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val executor: Executor = mainExecutor
            val cb = object : TelephonyCallback(), TelephonyCallback.CallStateListener {
                override fun onCallStateChanged(state: Int) {
                    this@MainActivity.onCallStateChanged(state)
                }
            }
            try {
                telephonyManager.registerTelephonyCallback(executor, cb)
                modernCallback = cb
            } catch (_: SecurityException) {}
        } else {
            @Suppress("DEPRECATION")
            val l = object : PhoneStateListener() {
                @Deprecated("Deprecated in Java")
                override fun onCallStateChanged(state: Int, phoneNumber: String?) {
                    this@MainActivity.onCallStateChanged(state)
                }
            }
            try {
                @Suppress("DEPRECATION")
                telephonyManager.listen(l, PhoneStateListener.LISTEN_CALL_STATE)
                legacyListener = l
            } catch (_: SecurityException) {}
        }
    }

    private fun unregisterCallStateListener() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            (modernCallback as? TelephonyCallback)?.let {
                try { telephonyManager.unregisterTelephonyCallback(it) } catch (_: Exception) {}
            }
        } else {
            legacyListener?.let {
                @Suppress("DEPRECATION")
                try { telephonyManager.listen(it, PhoneStateListener.LISTEN_NONE) } catch (_: Exception) {}
            }
        }
    }

    private fun renderStats() {
        binding.statTries.text = sessionTries.toString()
        binding.statTotal.text = totalTries.toString()
    }

    private fun addHistory(phone: String, tryNo: Int) {
        val time = DateFormat.format("HH:mm:ss", Date()).toString()
        val line = getString(R.string.history_line, time, tryNo, phone)
        binding.historyText.text = line + "\n" + binding.historyText.text
    }

    private fun markLastConnected() {
        val current = binding.historyText.text.toString().lines().toMutableList()
        if (current.isNotEmpty() && current[0].isNotBlank()) {
            current[0] = "✅ " + current[0]
            binding.historyText.text = current.joinToString("\n")
        }
    }

    private fun updateStatus(text: String) {
        binding.statusText.text = text
    }

    private fun toast(msg: String) {
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
    }

    private fun vibrate() {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                val vm = getSystemService(VIBRATOR_MANAGER_SERVICE) as VibratorManager
                vm.defaultVibrator.vibrate(VibrationEffect.createOneShot(80, VibrationEffect.DEFAULT_AMPLITUDE))
            } else {
                @Suppress("DEPRECATION")
                val v = getSystemService(VIBRATOR_SERVICE) as Vibrator
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    v.vibrate(VibrationEffect.createOneShot(80, VibrationEffect.DEFAULT_AMPLITUDE))
                } else {
                    @Suppress("DEPRECATION")
                    v.vibrate(80)
                }
            }
        } catch (_: Exception) {}
    }
}
