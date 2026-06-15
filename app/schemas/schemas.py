from pydantic import BaseModel, ConfigDict, Field, EmailStr
from typing import Literal


# ─── AUTHENTIFICATION ───────────────────────────────────────────

class UserCreate(BaseModel):
    # Pattern : 3-50 caractères alphanumériques + underscore/tiret
    username: str = Field(
        ..., min_length=3, max_length=50,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Lettres, chiffres, '_' et '-' uniquement."
    )
    email:    EmailStr
    # Limite à 72 octets car bcrypt tronque au-delà.
    password: str = Field(..., min_length=8, max_length=72)


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type:   str


# ─── INPUT EMPLOYÉ ──────────────────────────────────────────────
# Les Literal[...] garantissent que les valeurs catégorielles
# soient bien parmi celles connues du modèle entraîné.

DepartmentType    = Literal["Sales", "Research & Development", "Human Resources"]
EducationFieldType = Literal[
    "Life Sciences", "Medical", "Marketing",
    "Technical Degree", "Human Resources", "Other"
]
JobRoleType = Literal[
    "Sales Executive", "Research Scientist", "Laboratory Technician",
    "Manufacturing Director", "Healthcare Representative", "Manager",
    "Sales Representative", "Research Director", "Human Resources"
]
BusinessTravelType = Literal["Non-Travel", "Travel_Rarely", "Travel_Frequently"]
MaritalStatusType  = Literal["Single", "Married", "Divorced"]
GenderType         = Literal["Male", "Female"]
OverTimeType       = Literal["Yes", "No"]


class EmployeeInput(BaseModel):
    Age:                     int   = Field(..., ge=18,   le=65)
    DailyRate:               int   = Field(..., ge=100,  le=2000)
    DistanceFromHome:        int   = Field(..., ge=1,    le=100)
    Education:               int   = Field(..., ge=1,    le=5)
    EnvironmentSatisfaction: int   = Field(..., ge=1,    le=4)
    Gender:                  GenderType
    HourlyRate:              int   = Field(..., ge=30,   le=100)
    JobInvolvement:          int   = Field(..., ge=1,    le=4)
    JobLevel:                int   = Field(..., ge=1,    le=5)
    JobSatisfaction:         int   = Field(..., ge=1,    le=4)
    MonthlyIncome:           float = Field(..., ge=1000, le=25000)
    MonthlyRate:             int   = Field(..., ge=1000, le=30000)
    NumCompaniesWorked:      int   = Field(..., ge=0,    le=10)
    OverTime:                OverTimeType
    PercentSalaryHike:       int   = Field(..., ge=0,    le=25)
    PerformanceRating:       int   = Field(..., ge=1,    le=4)
    RelationshipSatisfaction:int   = Field(..., ge=1,    le=4)
    StockOptionLevel:        int   = Field(..., ge=0,    le=3)
    TotalWorkingYears:       int   = Field(..., ge=0,    le=40)
    TrainingTimesLastYear:   int   = Field(..., ge=0,    le=6)
    WorkLifeBalance:         int   = Field(..., ge=1,    le=4)
    YearsAtCompany:          int   = Field(..., ge=0,    le=40)
    YearsInCurrentRole:      int   = Field(..., ge=0,    le=20)
    YearsSinceLastPromotion: int   = Field(..., ge=0,    le=15)
    YearsWithCurrManager:    int   = Field(..., ge=0,    le=20)
    BusinessTravel:          BusinessTravelType
    Department:              DepartmentType
    EducationField:          EducationFieldType
    JobRole:                 JobRoleType
    MaritalStatus:           MaritalStatusType

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "Age": 35, "DailyRate": 800, "DistanceFromHome": 5,
                "Education": 3, "EnvironmentSatisfaction": 3,
                "Gender": "Male", "HourlyRate": 65, "JobInvolvement": 3,
                "JobLevel": 2, "JobSatisfaction": 3, "MonthlyIncome": 5000,
                "MonthlyRate": 14000, "NumCompaniesWorked": 2, "OverTime": "No",
                "PercentSalaryHike": 14, "PerformanceRating": 3,
                "RelationshipSatisfaction": 3, "StockOptionLevel": 1,
                "TotalWorkingYears": 8, "TrainingTimesLastYear": 3,
                "WorkLifeBalance": 3, "YearsAtCompany": 4,
                "YearsInCurrentRole": 2, "YearsSinceLastPromotion": 1,
                "YearsWithCurrManager": 2, "BusinessTravel": "Travel_Rarely",
                "Department": "Research & Development",
                "EducationField": "Life Sciences",
                "JobRole": "Research Scientist", "MaritalStatus": "Married"
            }
        }
    )


# ─── OUTPUT PRÉDICTION ──────────────────────────────────────────

class PredictionOutput(BaseModel):
    attrition_probability: float
    attrition_risk:        str
    prediction:            bool
    message:               str


class WellbeingDimensions(BaseModel):
    satisfaction:              float
    equilibre_pro_perso:       float
    stabilite_professionnelle: float
    remuneration:              float


class WellbeingOutput(BaseModel):
    wellbeing_score: float
    wellbeing_level: str
    alert:           bool
    dimensions:      WellbeingDimensions
    recommandations: list[str]



# ─── EXPLICABILITÉ ──────────────────────────────────────────────

class FactorContribution(BaseModel):
    """Contribution d'un facteur à la décision de prédiction."""
    feature:         str
    label:           str
    contribution:    float
    relative_weight: float
    raw_value:       float
    is_aggravating:  bool


class ExplainOutput(BaseModel):
    """Résultat de l'explication d'une prédiction d'attrition."""
    attrition_probability: float
    attrition_risk:        str
    aggravating_factors:   list[FactorContribution]
    protective_factors:    list[FactorContribution]
    explanation_note:      str
