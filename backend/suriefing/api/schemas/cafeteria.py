from datetime import date

from pydantic import BaseModel


class MealOut(BaseModel):
    meal_type: str
    label: str                       # 조식/중식/석식
    corner: str
    menu: list[str]
    start_time: str | None
    end_time: str | None
    price: int | None


class CafeteriaDayOut(BaseModel):
    key: str
    name: str
    location: str | None
    meals: list[MealOut]
    message: str | None = None       # 그날 올라온 식단이 없을 때 화면에 띄울 안내(있으면 meals 는 빈 배열)


class CafeteriaOut(BaseModel):
    date: date
    cafeterias: list[CafeteriaDayOut]


class CafeteriaWeekOut(BaseModel):
    week_start: date
    week_end: date
    days: list[CafeteriaOut]
