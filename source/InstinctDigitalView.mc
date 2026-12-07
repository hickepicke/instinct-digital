import Toybox.ActivityMonitor;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.Weather;
import Toybox.WatchUi;

// Digital watch face: weather on top, big time, date, and steps/battery
// as arcs on the left/right edge with their values at the bottom.
class InstinctDigitalView extends WatchUi.WatchFace {

    private const COLOR_ACCENT = 0x50A5E6;   // blue (same as the rain icon): steps
    private const COLOR_BATTERY = 0x63A922;  // green: battery
    private const COLOR_LOW = 0xE24B4A;      // red: battery at 25% or lower
    private const COLOR_TRACK = 0x3A3A3A;    // unfilled arc, visible on AMOLED
    private const COLOR_MUTED = 0x8A8A8A;    // labels

    private var _sleeping as Boolean = false;

    // Our own engraving-style stroke lettering (tools/stroke_font.py),
    // turned into bitmap fonts by tools/make_fonts.py.
    private var _timeFont as FontResource;
    private var _mediumFont as FontResource;
    private var _smallFont as FontResource;

    // Current weather icon, cached by its name (see weatherIcon).
    private var _icon as BitmapResource? = null;
    private var _iconKey as String? = null;

    function initialize() {
        WatchFace.initialize();
        _timeFont = WatchUi.loadResource(Rez.Fonts.TimeFont) as FontResource;
        _mediumFont = WatchUi.loadResource(Rez.Fonts.MediumFont) as FontResource;
        _smallFont = WatchUi.loadResource(Rez.Fonts.SmallFont) as FontResource;
    }

    function onLayout(dc as Dc) as Void {
    }

    function onUpdate(dc as Dc) as Void {
        var w = dc.getWidth();
        var h = dc.getHeight();
        var cx = w / 2;
        var cy = h / 2;

        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();

        var clock = System.getClockTime();
        var timeStr = formatTime(clock);
        var dateStr = formatDate();

        if (_sleeping) {
            drawAlwaysOn(dc, cx, cy, h, timeStr, dateStr, clock.min);
            return;
        }

        drawArcs(dc, cx, cy, w);
        drawWeather(dc, cx, h);

        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, cy - h * 0.02, _timeFont, timeStr,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, cy + h * 0.14, _mediumFont, dateStr,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        drawStats(dc, cx, w, h);
    }

    // Low-power (wrist down) view for AMOLED: dim, small, and shifted a few
    // pixels every minute so no pixel stays lit in the same place.
    private function drawAlwaysOn(dc as Dc, cx as Number, cy as Number, h as Number,
            timeStr as String, dateStr as String, minute as Number) as Void {
        var dx = (minute % 5 - 2) * 4;
        var dy = ((minute / 5) % 5 - 2) * 4;

        dc.setColor(0x7A7A7A, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx + dx, cy + dy, _timeFont, timeStr,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        dc.setColor(0x4A4A4A, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx + dx, cy + dy + h * 0.13, _smallFont, dateStr,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // Left arc = steps toward goal (fills bottom to top),
    // right arc = battery (fills bottom to top).
    private function drawArcs(dc as Dc, cx as Number, cy as Number, w as Number) as Void {
        var pen = (w * 0.025).toNumber();
        var r = cx - pen;
        dc.setPenWidth(pen);

        dc.setColor(COLOR_TRACK, Graphics.COLOR_TRANSPARENT);
        dc.drawArc(cx, cy, r, Graphics.ARC_CLOCKWISE, 225, 135);
        dc.drawArc(cx, cy, r, Graphics.ARC_COUNTER_CLOCKWISE, 315, 45);

        var steps = stepProgress();
        if (steps > 0.01) {
            dc.setColor(COLOR_ACCENT, Graphics.COLOR_TRANSPARENT);
            dc.drawArc(cx, cy, r, Graphics.ARC_CLOCKWISE, 225, 225 - (90 * steps).toNumber());
        }

        var battery = System.getSystemStats().battery / 100.0;
        if (battery > 0.01) {
            dc.setColor(battery <= 0.25 ? COLOR_LOW : COLOR_BATTERY, Graphics.COLOR_TRANSPARENT);
            dc.drawArc(cx, cy, r, Graphics.ARC_COUNTER_CLOCKWISE, 315,
                (315 + (90 * battery).toNumber()) % 360);
        }

        dc.setPenWidth(1);
    }

    private function drawWeather(dc as Dc, cx as Number, h as Number) as Void {
        var conditions = Weather.getCurrentConditions();
        if (conditions == null) {
            return;
        }
        var temp = conditions.temperature;
        if (temp == null) {
            return;
        }

        // Always Celsius, regardless of the watch's unit setting.
        var text = temp.format("%d") + "c";
        var y = h * 0.19;
        var icon = weatherIcon(conditions);

        // Icon and temperature are centered together as one group.
        var gap = 10;
        var textW = dc.getTextWidthInPixels(text, _mediumFont);
        var iconW = icon != null ? icon.getWidth() + gap : 0;
        var x = cx - (iconW + textW) / 2;

        if (icon != null) {
            // make_fonts.py centers the digits on the line, so the icon
            // shares the text's vertical center.
            dc.drawBitmap(x, y - icon.getHeight() / 2, icon);
        }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x + iconW, y, _mediumFont, text,
            Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    private function drawStats(dc as Dc, cx as Number, w as Number, h as Number) as Void {
        var steps = ActivityMonitor.getInfo().steps;
        if (steps == null) {
            steps = 0;
        }
        var battery = System.getSystemStats().battery;
        // Columns sit apart and slightly high so a 5-digit step count
        // (up to 99999) keeps clear of both the arc and the battery value.
        var leftX = cx - w * 0.17;
        var rightX = cx + w * 0.18;
        var valueY = h * 0.78;
        var labelY = h * 0.85;

        // Each number takes its arc's color, so the two never read as one.
        dc.setColor(COLOR_ACCENT, Graphics.COLOR_TRANSPARENT);
        dc.drawText(leftX, valueY, _mediumFont, steps.format("%d"),
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(battery <= 25 ? COLOR_LOW : COLOR_BATTERY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(rightX, valueY, _mediumFont, battery.format("%d"),
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        dc.setColor(COLOR_MUTED, Graphics.COLOR_TRANSPARENT);
        dc.drawText(leftX, labelY, _smallFont, "steps",
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.drawText(rightX, labelY, _smallFont, "battery",
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    private function stepProgress() as Float {
        var info = ActivityMonitor.getInfo();
        var steps = info.steps;
        var goal = info.stepGoal;
        if (steps == null || goal == null || goal == 0) {
            return 0.0;
        }
        var p = steps.toFloat() / goal;
        return p > 1.0 ? 1.0 : p;
    }

    // Always 24-hour, regardless of the watch's time setting.
    private function formatTime(clock as System.ClockTime) as String {
        return clock.hour.format("%02d") + ":" + clock.min.format("%02d");
    }

    // e.g. "Thu 26 Nov"
    private function formatDate() as String {
        var info = Gregorian.info(Time.now(), Time.FORMAT_MEDIUM);
        // The lettering is lowercase only, e.g. "mon 30 nov".
        var text = info.day_of_week + " " + info.day.format("%d") + " " + info.month;
        return text.toLower();
    }

    // Loads only the icon currently needed and keeps it until the weather
    // (or day/night) changes.
    private function weatherIcon(conditions as Weather.CurrentConditions) as BitmapResource? {
        var key = iconKey(conditions.condition);
        if (key == null) {
            return null;
        }
        if (key.equals("clear") || key.equals("partly")) {
            key = key + (isNight(conditions) ? "_night" : "_day");
        }
        if (_icon == null || _iconKey == null || !key.equals(_iconKey)) {
            var ids = {
                "clear_day" => Rez.Drawables.WxClearDay,
                "clear_night" => Rez.Drawables.WxClearNight,
                "partly_day" => Rez.Drawables.WxPartlyDay,
                "partly_night" => Rez.Drawables.WxPartlyNight,
                "cloudy" => Rez.Drawables.WxCloudy,
                "rain" => Rez.Drawables.WxRain,
                "snow" => Rez.Drawables.WxSnow,
                "thunder" => Rez.Drawables.WxThunder,
                "fog" => Rez.Drawables.WxFog
            };
            _icon = WatchUi.loadResource(ids[key] as ResourceId) as BitmapResource;
            _iconKey = key;
        }
        return _icon;
    }

    // Night is between sunset and sunrise at the weather's location, with
    // 19:00-07:00 as a fallback when sunrise/sunset isn't available.
    private function isNight(conditions as Weather.CurrentConditions) as Boolean {
        var now = Time.now();
        var loc = conditions.observationLocationPosition;
        if (loc != null && (Weather has :getSunrise)) {
            var rise = Weather.getSunrise(loc, now);
            var set = Weather.getSunset(loc, now);
            if (rise != null && set != null) {
                return now.lessThan(rise) || now.greaterThan(set);
            }
        }
        var hour = System.getClockTime().hour;
        return hour < 7 || hour >= 19;
    }

    // Groups Garmin's ~50 weather conditions into the icon set drawn by
    // tools/make_icons.py. Anything unlisted shows as cloudy.
    private function iconKey(condition as Number?) as String? {
        if (condition == null) {
            return null;
        }
        var groups = {
            Weather.CONDITION_CLEAR => "clear",
            Weather.CONDITION_MOSTLY_CLEAR => "clear",
            Weather.CONDITION_FAIR => "clear",
            Weather.CONDITION_PARTLY_CLOUDY => "partly",
            Weather.CONDITION_PARTLY_CLEAR => "partly",
            Weather.CONDITION_THIN_CLOUDS => "partly",
            Weather.CONDITION_MOSTLY_CLOUDY => "cloudy",
            Weather.CONDITION_CLOUDY => "cloudy",
            Weather.CONDITION_RAIN => "rain",
            Weather.CONDITION_LIGHT_RAIN => "rain",
            Weather.CONDITION_HEAVY_RAIN => "rain",
            Weather.CONDITION_SHOWERS => "rain",
            Weather.CONDITION_LIGHT_SHOWERS => "rain",
            Weather.CONDITION_HEAVY_SHOWERS => "rain",
            Weather.CONDITION_SCATTERED_SHOWERS => "rain",
            Weather.CONDITION_CHANCE_OF_SHOWERS => "rain",
            Weather.CONDITION_CLOUDY_CHANCE_OF_RAIN => "rain",
            Weather.CONDITION_DRIZZLE => "rain",
            Weather.CONDITION_FREEZING_RAIN => "rain",
            Weather.CONDITION_SQUALL => "rain",
            Weather.CONDITION_SNOW => "snow",
            Weather.CONDITION_LIGHT_SNOW => "snow",
            Weather.CONDITION_HEAVY_SNOW => "snow",
            Weather.CONDITION_FLURRIES => "snow",
            Weather.CONDITION_CHANCE_OF_SNOW => "snow",
            Weather.CONDITION_CLOUDY_CHANCE_OF_SNOW => "snow",
            Weather.CONDITION_WINTRY_MIX => "snow",
            Weather.CONDITION_RAIN_SNOW => "snow",
            Weather.CONDITION_LIGHT_RAIN_SNOW => "snow",
            Weather.CONDITION_HEAVY_RAIN_SNOW => "snow",
            Weather.CONDITION_CHANCE_OF_RAIN_SNOW => "snow",
            Weather.CONDITION_CLOUDY_CHANCE_OF_RAIN_SNOW => "snow",
            Weather.CONDITION_SLEET => "snow",
            Weather.CONDITION_ICE_SNOW => "snow",
            Weather.CONDITION_ICE => "snow",
            Weather.CONDITION_HAIL => "snow",
            Weather.CONDITION_THUNDERSTORMS => "thunder",
            Weather.CONDITION_SCATTERED_THUNDERSTORMS => "thunder",
            Weather.CONDITION_CHANCE_OF_THUNDERSTORMS => "thunder",
            Weather.CONDITION_TROPICAL_STORM => "thunder",
            Weather.CONDITION_HURRICANE => "thunder",
            Weather.CONDITION_TORNADO => "thunder",
            Weather.CONDITION_FOG => "fog",
            Weather.CONDITION_MIST => "fog",
            Weather.CONDITION_HAZY => "fog",
            Weather.CONDITION_HAZE => "fog",
            Weather.CONDITION_SMOKE => "fog",
            Weather.CONDITION_DUST => "fog",
            Weather.CONDITION_SAND => "fog",
            Weather.CONDITION_SANDSTORM => "fog",
            Weather.CONDITION_VOLCANIC_ASH => "fog"
        };
        var key = groups.get(condition) as String?;
        return key != null ? key : "cloudy";
    }

    function onEnterSleep() as Void {
        _sleeping = true;
        WatchUi.requestUpdate();
    }

    function onExitSleep() as Void {
        _sleeping = false;
        WatchUi.requestUpdate();
    }
}
