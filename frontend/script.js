const form = document.getElementById("commute-form");
const statusMessage = document.getElementById("status-message");
const submitButton = document.getElementById("submit-button");
const timeZone = document.documentElement.dataset.timeZone;

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

async function loadBackendDate() {
    try {
        const response = await fetch("/api/date");
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error || "Unable to load the backend date.");
        }
        setText("current-date", data.current_date);
    } catch (error) {
        setText("current-date", error.message || "Unable to load today's date.");
    }
}

loadBackendDate();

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

let activeTripPayload = null;
let liveRefreshInProgress = false;
const LIVE_REFRESH_INTERVAL_MS = 5 * 60 * 1000;

function updateDashboardDisplay(data) {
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
    setText("traffic-estimate-note", trafficNotes[data.commute.traffic_estimate_type] || "");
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
}

async function refreshDashboard(payload, liveUpdate = false) {
    if (liveRefreshInProgress) return;
    liveRefreshInProgress = true;
    submitButton.disabled = true;
    statusMessage.textContent = liveUpdate
        ? "Refreshing live travel and weather updates..."
        : "Checking NOAA weather and commute information...";
    statusMessage.style.color = "#b45309";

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

        updateDashboardDisplay(data);
        const updatedAt = new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
        statusMessage.textContent = liveUpdate
            ? `Live travel update received at ${updatedAt}.`
            : "Your commute plan is ready.";
        statusMessage.style.color = "#15803d";
        setText("live-update-status", `Live updates: every 5 minutes (last updated ${updatedAt}).`);
    } catch (error) {
        statusMessage.textContent = error.message || "The dashboard request failed. Please try again.";
        statusMessage.style.color = "#b45309";
        if (error.message && error.message.includes("Arrival time must be in the future")) {
            activeTripPayload = null;
            setText("live-update-status", "Live updates stopped because the arrival time passed. Submit a new future trip.");
        } else {
            setText("live-update-status", "Live update paused. Submit the trip again or review the error above.");
        }
    } finally {
        liveRefreshInProgress = false;
        submitButton.disabled = false;
    }
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    activeTripPayload = {
        origin: document.getElementById("origin").value.trim(),
        destination: document.getElementById("destination").value.trim(),
        arrival_time: document.getElementById("arrival-time").value,
        travel_mode: document.getElementById("travel-mode").value
    };
    await refreshDashboard(activeTripPayload);
});

setInterval(() => {
    if (activeTripPayload && !document.hidden) {
        refreshDashboard(activeTripPayload, true);
    }
}, LIVE_REFRESH_INTERVAL_MS);

const taskForm = document.getElementById("task-form");
const taskName = document.getElementById("task-name");
const taskDue = document.getElementById("task-due");
const taskList = document.getElementById("task-list");
const taskStatus = document.getElementById("task-status");
const TASK_STORAGE_KEY = "personal-dashboard-tasks";

function loadTasks() {
    try {
        const tasks = JSON.parse(localStorage.getItem(TASK_STORAGE_KEY) || "[]");
        return Array.isArray(tasks) ? tasks : [];
    } catch {
        return [];
    }
}

function saveTasks(tasks) {
    localStorage.setItem(TASK_STORAGE_KEY, JSON.stringify(tasks));
}

function formatTaskDue(value) {
    return new Date(taskDueTimestamp(value)).toLocaleString([], {
        weekday: "short",
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        timeZone
    });
}

function taskDueTimestamp(value) {
    if (typeof value !== "string" || !value.includes("T")) return new Date(value).getTime();
    const [datePart, timePart = "00:00"] = value.split("T");
    const [year, month, day] = datePart.split("-").map(Number);
    const [hour, minute] = timePart.split(":").map(Number);
    let timestamp = Date.UTC(year, month - 1, day, hour, minute);

    for (let attempt = 0; attempt < 3; attempt++) {
        const parts = new Intl.DateTimeFormat("en-US", {
            timeZone,
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
            hour: "2-digit",
            minute: "2-digit",
            hourCycle: "h23"
        }).formatToParts(new Date(timestamp));
        const displayed = Object.fromEntries(parts.map(({ type, value: part }) => [type, part]));
        const displayedTimestamp = Date.UTC(
            Number(displayed.year),
            Number(displayed.month) - 1,
            Number(displayed.day),
            Number(displayed.hour),
            Number(displayed.minute)
        );
        const adjustment = Date.UTC(year, month - 1, day, hour, minute) - displayedTimestamp;
        timestamp += adjustment;
    }
    return timestamp;
}

function formatTimeLeft(due) {
    const milliseconds = taskDueTimestamp(due) - Date.now();
    if (milliseconds <= 0) {
        const elapsed = Math.abs(milliseconds);
        return elapsed < 60 * 1000
            ? "Due now"
            : `Overdue by ${formatDuration(elapsed)}`;
    }
    return `${formatDuration(milliseconds)} left`;
}

function formatDuration(milliseconds) {
    const totalMinutes = Math.ceil(milliseconds / (60 * 1000));
    const days = Math.floor(totalMinutes / (24 * 60));
    const hours = Math.floor((totalMinutes % (24 * 60)) / 60);
    const minutes = totalMinutes % 60;
    if (days > 0) return `${days}d ${hours}h`;
    if (hours > 0) return `${hours}h ${minutes}m`;
    return `${minutes}m`;
}

function renderTasks() {
    const tasks = loadTasks().sort((a, b) => {
        if (a.completed !== b.completed) return a.completed ? 1 : -1;
        return taskDueTimestamp(a.due) - taskDueTimestamp(b.due);
    });

    taskList.replaceChildren();
    if (tasks.length === 0) {
        const empty = document.createElement("p");
        empty.className = "task-empty";
        empty.textContent = "No tasks yet. Add one above.";
        taskList.appendChild(empty);
        return;
    }

    tasks.forEach((task) => {
        const item = document.createElement("article");
        item.className = `task-item${task.completed ? " completed" : ""}`;

        const details = document.createElement("div");
        details.className = "task-details";
        const name = document.createElement("strong");
        name.className = "task-name";
        name.textContent = task.name;
        const due = document.createElement("span");
        due.className = "task-due";
        due.textContent = `Due ${formatTaskDue(task.due)}`;
        details.append(name, due);

        const timeLeft = document.createElement("span");
        timeLeft.className = "task-time-left";
        if (task.completed) {
            timeLeft.textContent = "Completed";
        } else {
            timeLeft.textContent = formatTimeLeft(task.due);
            if (taskDueTimestamp(task.due) <= Date.now()) timeLeft.classList.add("overdue");
        }

        const actions = document.createElement("div");
        actions.className = "task-actions";
        const complete = document.createElement("button");
        complete.type = "button";
        complete.dataset.action = "toggle";
        complete.dataset.id = task.id;
        complete.textContent = task.completed ? "Restore" : "Done";
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "delete-task";
        remove.dataset.action = "delete";
        remove.dataset.id = task.id;
        remove.textContent = "Delete";
        actions.append(complete, remove);

        item.append(details, timeLeft, actions);
        taskList.appendChild(item);
    });
}

taskForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const name = taskName.value.trim();
    const due = taskDue.value;
    if (!name || !due) return;

    const tasks = loadTasks();
    tasks.push({
        id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
        name,
        due,
        completed: false
    });
    saveTasks(tasks);
    taskName.value = "";
    taskDue.value = dateTimeLocalValue(new Date(Date.now() + 24 * 60 * 60 * 1000));
    taskStatus.textContent = "Task added.";
    renderTasks();
});

taskList.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const tasks = loadTasks();
    const task = tasks.find((entry) => entry.id === button.dataset.id);
    if (!task) return;

    if (button.dataset.action === "delete") {
        saveTasks(tasks.filter((entry) => entry.id !== task.id));
        taskStatus.textContent = "Task deleted.";
    } else {
        task.completed = !task.completed;
        saveTasks(tasks);
        taskStatus.textContent = task.completed ? "Task completed." : "Task restored.";
    }
    renderTasks();
});

taskDue.value = dateTimeLocalValue(new Date(Date.now() + 24 * 60 * 60 * 1000));
renderTasks();
setInterval(renderTasks, 1000);
