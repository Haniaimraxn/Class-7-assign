import os
import json
import datetime as dt
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, Tuple

import streamlit as st

# -----------------------------
# OOP: Habit Model
# -----------------------------
class Habit(ABC):
    def __init__(self, name: str):
        self.name = name
        self.streak: int = 0
        # last_completed stores either a date (YYYY-MM-DD) for Daily
        # or a (year, week) tuple for Weekly
        self.last_completed: Optional[Any] = None

    @abstractmethod
    def complete(self) -> str:
        """Mark habit complete according to its frequency rules."""
        ...

    @abstractmethod
    def type_name(self) -> str:
        ...

    @abstractmethod
    def last_completed_display(self) -> str:
        ...

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type_name(),
            "name": self.name,
            "streak": self.streak,
            "last_completed": self.last_completed,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Habit":
        habit_type = data.get("type")
        name = data.get("name", "")
        if habit_type == "Daily":
            h = DailyHabit(name)
        elif habit_type == "Weekly":
            h = WeeklyHabit(name)
        else:
            raise ValueError(f"Unknown habit type: {habit_type}")
        h.streak = int(data.get("streak", 0))
        h.last_completed = data.get("last_completed")
        return h


class DailyHabit(Habit):
    def type_name(self) -> str:
        return "Daily"

    def complete(self) -> str:
        today = dt.date.today().isoformat()
        if self.last_completed != today:
          
            if isinstance(self.last_completed, str):
                pass
            self.streak += 1
            self.last_completed = today
            return f"✅ Daily habit '{self.name}' completed! Streak: {self.streak}"
        return f"⚠️ Already completed '{self.name}' today."

    def last_completed_display(self) -> str:
        return self.last_completed or "—"


class WeeklyHabit(Habit):
    def type_name(self) -> str:
        return "Weekly"

    def _current_year_week(self) -> Tuple[int, int]:
        iso = dt.date.today().isocalendar()
        return (iso[0], iso[1])  # (year, week)

    def complete(self) -> str:
        current = self._current_year_week()
        if self.last_completed != list(current):
            # Store as list for JSON
            self.streak += 1
            self.last_completed = list(current)
            return f"✅ Weekly habit '{self.name}' completed! Streak: {self.streak}"
        return f"⚠️ Already completed '{self.name}' this week."

    def last_completed_display(self) -> str:
        if isinstance(self.last_completed, list) and len(self.last_completed) == 2:
            y, w = self.last_completed
            return f"{y}-W{w}"
        return "—"


# -----------------------------
# OOP: Reward System
# -----------------------------
class RewardSystem:
    def __init__(self) -> None:
        self.points: int = 0

    def give_reward(self, habit: Habit) -> str:
        # Polymorphic reward based on habit type
        if isinstance(habit, DailyHabit):
            earned = 10
        elif isinstance(habit, WeeklyHabit):
            earned = 20
        else:
            earned = 5
        self.points += earned
        return f"🎉 Earned {earned} points! Total: {self.points}"

    def to_dict(self) -> Dict[str, Any]:
        return {"points": self.points}

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "RewardSystem":
        r = RewardSystem()
        r.points = int(data.get("points", 0))
        return r


# -----------------------------
# OOP: User Aggregate
# -----------------------------
class User:
    def __init__(self, username: str) -> None:
        self.username = username
        self.habits: List[Habit] = []
        self.rewards = RewardSystem()

    def add_habit(self, habit: Habit) -> None:
        self.habits.append(habit)

    def complete_habit(self, habit_name: str) -> str:
        for h in self.habits:
            if h.name == habit_name:
                msg = h.complete()
                reward_msg = self.rewards.give_reward(h)
                return f"{msg}\n{reward_msg}"
        return "❌ Habit not found."

    def to_dict(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "habits": [h.to_dict() for h in self.habits],
            "rewards": self.rewards.to_dict(),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "User":
        u = User(data.get("username", "user"))
        u.habits = [Habit.from_dict(hd) for hd in data.get("habits", [])]
        u.rewards = RewardSystem.from_dict(data.get("rewards", {}))
        return u


# -----------------------------
# Persistence
# -----------------------------
DATA_DIR = os.path.join(".", "data")

def _user_path(username: str) -> str:
    os.makedirs(DATA_DIR, exist_ok=True)
    safe = "".join(c for c in username if c.isalnum() or c in ("-", "_"))
    return os.path.join(DATA_DIR, f"{safe}.json")

def save_user(user: User) -> None:
    with open(_user_path(user.username), "w", encoding="utf-8") as f:
        json.dump(user.to_dict(), f, ensure_ascii=False, indent=2)

def load_user(username: str) -> User:
    path = _user_path(username)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return User.from_dict(data)
    return User(username)


# -----------------------------
# Streamlit UI
# -----------------------------
st.set_page_config(page_title="Habit Tracker (OOP)", page_icon="✅", layout="centered")
st.title("Habit Tracker + Gamified 🎯")
st.caption("Daily & weekly habits with streaks and rewards.")

# --- Auth-lite (username only for demo) ---
if "username" not in st.session_state:
    st.session_state.username = None
if "user" not in st.session_state:
    st.session_state.user = None

with st.sidebar:
    st.header("Sign In")
    username_input = st.text_input("Username", value=st.session_state.username or "")
    if st.button("Load / Create Account", use_container_width=True):
        if username_input.strip():
            st.session_state.username = username_input.strip()
            st.session_state.user = load_user(st.session_state.username)
            st.success(f"Welcome, {st.session_state.username}!")
        else:
            st.error("Please enter a username.")

if not st.session_state.user:
    st.info("Enter a username in the sidebar to get started.")
    st.stop()

user: User = st.session_state.user

# --- Sidebar: Add Habit ---
with st.sidebar:
    st.divider()
    st.header("Add Habit")
    new_name = st.text_input("Habit name", key="new_habit_name")
    new_type = st.selectbox("Type", ["Daily", "Weekly"], key="new_habit_type")
    if st.button("Add Habit", type="primary", use_container_width=True):
        if not new_name.strip():
            st.warning("Please enter a habit name.")
        elif any(h.name == new_name for h in user.habits):
            st.warning("A habit with this name already exists.")
        else:
            habit = DailyHabit(new_name) if new_type == "Daily" else WeeklyHabit(new_name)
            user.add_habit(habit)
            save_user(user)
            st.success(f"Added {new_type} habit: {new_name}")

# --- Main: Dashboard ---
left, right = st.columns([2, 1])
with left:
    st.subheader("Your Habits")
    if not user.habits:
        st.write("No habits yet. Add one from the sidebar.")
    else:
        for idx, h in enumerate(user.habits):
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([3, 1.2, 1.2, 2])
                c1.markdown(f"**{h.name}**\n\nType: `{h.type_name()}`")
                c2.metric("Streak", h.streak)
                c3.write(f"Last: {h.last_completed_display()}")
                if c4.button("Complete ✅", key=f"complete_{idx}"):
                    msg = user.complete_habit(h.name)
                    save_user(user)
                    st.success(msg)

with right:
    st.subheader("Rewards")
    st.metric("Points", user.rewards.points)
    st.caption("Daily +10, Weekly +20")

    st.divider()
    st.subheader("Quick Actions")
    # Complete via dropdown
    habit_names = [h.name for h in user.habits]
    selected = st.selectbox("Complete habit", options=["—"] + habit_names, index=0)
    if selected != "—" and st.button("Complete Selected", key="complete_selected", use_container_width=True):
        msg = user.complete_habit(selected)
        save_user(user)
        st.success(msg)

    st.divider()
    if st.button("Save Now 💾", use_container_width=True):
        save_user(user)
        st.toast("Saved!")

    if st.button("Reset Points ♻️", use_container_width=True):
        user.rewards.points = 0
        save_user(user)
        st.info("Points reset to 0.")

# Footer
st.divider()
st.caption ("Built with ❤️ using Python OOP + Streamlit.")
