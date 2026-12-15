from pydantic import BaseModel, Field

from suriefing.shared.enums import MAX_GRADE, Affiliation, EnrollmentStatus, Language, Theme


class ProfileIn(BaseModel):
    affiliation: Affiliation = Affiliation.UNDERGRAD
    major: str | None = Field(default=None, max_length=100)
    enrollment_status: EnrollmentStatus = EnrollmentStatus.ENROLLED
    grade: int | None = Field(default=None, ge=1, le=MAX_GRADE)   # 5=초과학기
    dorm_resident: bool = False
    international_student: bool = False
    shuttle_user: bool = False


class ProfileOut(ProfileIn):
    model_config = {'from_attributes': True}


class SettingsIn(BaseModel):
    notify_enabled: bool | None = None
    theme: Theme | None = None
    language: Language | None = None


class SettingsOut(BaseModel):
    model_config = {'from_attributes': True}
    notify_enabled: bool
    theme: str
    language: str


class UserOut(BaseModel):
    id: int
    nickname: str
    profile_image: str | None
    profile: ProfileOut
    settings: SettingsOut
    profile_completed: bool          # 마이 화면 '프로필을 설정해 주세요' 안내용
    followed_building_ids: list[int]
