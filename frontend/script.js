const form = document.getElementById("commute-form");
const statusMessage = document.getElementById("status-message");
const submitButton = document.getElementById("submit-button");
const timeZone = document.documentElement.dataset.timeZone;

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

function formatDateTime(value) {
    return new Date(value).toLocaleString([], {
        weekday: "short",
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        timeZone
    });
}

function dateTimeLocalValue(date) {
    const parts = new Intl.DateTimeFormat("en-US", {
        timeZone,
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23"
    }).formatToParts(date);
    const values = Object.fromEntries(
        parts.map(({ type, value }) => [type, value])
    );
    return `${values.year}-${values.month}-${values.day}T${values.hour}:${values.minute}`;
}

function updateClock() {
    setText("current-time", new Date().toLocaleTimeString([], {
        hour: "numeric",
        minute: "2-digit",
        timeZone
    }));
}

document.getElementById("time-zone-label").textContent = `Time zone: ${timeZone}`;
updateClock();
setInterval(updateClock, 1000);

const defaultArrival = new Date(Date.now() + 60 * 60 * 1000);
defaultArrival.setMinutes(Math.ceil(defaultArrival.getMinutes() / 5) * 5, 0, 0);
document.getElementById("arrival-time").value = dateTimeLocalValue(defaultArrival);

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    statusMessage.textContent = "Checking NOAA weather and commute information...";
    statusMessage.style.color = "#b45309";
    submitButton.disabled = true;

    const payload = {
        origin: document.getElementById("origin").value.trim(),
        destination: document.getElementById("destination").value.trim(),
        arrival_time: document.getElementById("arrival-time").value,
        travel_mode: document.getElementById("travel-mode").value
    };

    try {
        const response = await fetch("/api/dashboard", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        let data;
        try {
            data = await response.json();
        } catch {
            throw new Error("The dashboard returned an invalid response. Please try again.");
        }
        if (!response.ok) {
            throw new Error(data.error || "Something went wrong.");
        }

        setText("current-date", data.current_date);
        setText("current-time", data.current_time);
        setText("weather-description", data.weather.short_forecast);
        setText("weather-location", `Forecast for ${data.weather_location}`);
        setText(
            "temperature",
            `${data.weather.temperature ?? "--"}°${data.weather.temperature_unit || "F"}`
        );
        setText(
            "precipitation",
            data.weather.precipitation_probability == null
                ? "Unavailable"
                : `${data.weather.precipitation_probability}%`
        );
        setText("wind", data.weather.wind_speed || "Unavailable");
        setText("forecast-time", `Forecast period: ${formatDateTime(data.weather.forecast_time)}`);

        setText("commute-duration", `${data.commute.duration_minutes} minutes`);
        setText("normal-duration", `${data.commute.normal_duration_minutes} minutes`);
        setText("traffic-delay", `${data.commute.traffic_delay_minutes} minutes`);
        setText("weather-buffer", `${data.decision.weather_buffer_minutes} minutes`);

        const trafficNotes = {
            forecast: "Google's traffic estimate is for the expected departure time.",
            typical: "Typical travel time shown; future traffic forecasts are available for the next 7 days.",
            current: "Google's estimate reflects current traffic."
        };
        setText(
            "traffic-estimate-note",
            trafficNotes[data.commute.traffic_estimate_type] || ""
        );

        setText("departure-time", formatDateTime(data.decision.recommended_departure));
        setText("recommendation-text", data.decision.recommendation);
        setText(
            "total-time",
            `Recommended travel time: ${data.decision.total_recommended_travel_minutes} minutes`
        );

        const reasons = document.getElementById("weather-reasons");
        reasons.replaceChildren();
        data.decision.weather_reasons.forEach((reason) => {
            const item = document.createElement("li");
            item.textContent = reason;
            reasons.appendChild(item);
        });

        statusMessage.textContent = "Your commute plan is ready.";
        statusMessage.style.color = "#15803d";
    } catch (error) {
        statusMessage.textContent = error.message || "The dashboard request failed. Please try again.";
        statusMessage.style.color = "#b45309";
    } finally {
        submitButton.disabled = false;
    }
});
