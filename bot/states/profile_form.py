"""Состояния FSM для заполнения анкеты."""

from aiogram.fsm.state import State, StatesGroup


class ProfileForm(StatesGroup):
    pet_name = State()
    breed = State()
    photo = State()
    gender = State()
    age = State()
    comments = State()
