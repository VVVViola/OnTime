"""Delivery duration API. Run from backend with python -m uvicorn main:app."""
import json
from pathlib import Path
from typing import Literal
from catboost import CatBoostRegressor
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
metadata = json.loads((MODELS / "Model_Metadata.json").read_text())
categories = json.loads((MODELS / "categories.json").read_text())
sample = json.loads((ROOT / "sample_request.json").read_text())
features = metadata["selected_features"]
model = CatBoostRegressor()
model.load_model(str(MODELS / "Final_Delivery_Model.cbm"))
if model.feature_names_ != features or [features[i] for i in model.get_cat_feature_indices()] != list(categories):
    raise RuntimeError("Model schema does not match the exported metadata.")

class Order(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True,
                              json_schema_extra={"examples": [sample]})
    Road_Distance_km: float = Field(gt=0)
    Vehicle_Type: Literal[*categories["Vehicle_Type"]]
    Traffic_Level: Literal[*categories["Traffic_Level"]]
    Weather: Literal[*categories["Weather"]]
    Cuisine_Type: Literal[*categories["Cuisine_Type"]]
    Pickup_Zone: Literal[*categories["Pickup_Zone"]]
    Day_of_Week: Literal[*categories["Day_of_Week"]]
    Number_of_Signals: int = Field(ge=0)
    Order_Items: int = Field(ge=1)
    Order_Hour: int = Field(ge=0, le=23)
    Is_Festival: int = Field(ge=0, le=1)
    Restaurant_Load: Literal[*categories["Restaurant_Load"]]
    Delivery_Priority: Literal[*categories["Delivery_Priority"]]
    Dropoff_Zone: Literal[*categories["Dropoff_Zone"]]
    Restaurant_Rating: float = Field(ge=1, le=5)

class Prediction(BaseModel):
    predicted_total_minutes: float
    outside_observed_range: bool

app = FastAPI(title="Food Delivery Time", version="1.0",
    description="After rider assignment, estimate total minutes from order placement to delivery.")

@app.get("/", include_in_schema=False)
def open_docs():
    return RedirectResponse(url="/docs")

@app.get("/health")
def health():
    return {"status":"ok", "model":"CatBoost", "trees":model.tree_count_}

@app.get("/model-info")
def model_info():
    return {**metadata, "allowed_categories":categories, "duration_origin":"order placement"}

@app.post("/predict")
def predict(order: Order) -> Prediction:
    """Return total duration in minutes. Flag estimates outside the observed 10–180 minute range without clipping."""
    data = order.model_dump()
    value = float(model.predict([[data[name] for name in features]])[0])
    return Prediction(predicted_total_minutes=round(value, 4),
                      outside_observed_range=not 10 <= value <= 180)

if __package__:
    from .rag.pipeline import router as rag_router
else:
    from rag.pipeline import router as rag_router

app.include_router(rag_router, tags=["GrabFood support"])

if __package__:
    from .agent import run_agent
    from .rag.pipeline import Answer, Question
else:
    from agent import run_agent
    from rag.pipeline import Answer, Question


class AgentRequest(Question):
    order: Order | None = None
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"question": "How long will my order take and who do I contact if it is late?", "order": sample},
        {"question": "Does pickup incur a small order fee?"}
    ]})


class AgentResponse(BaseModel):
    record_id: str
    planner: str
    intent: Literal["prediction", "support", "combined"]
    tools: list[str]
    prediction: Prediction | None
    support_query: str | None
    support: Answer | None
    answer: str


@app.post("/agent", tags=["Delivery assistant"])
async def agent(body: AgentRequest) -> AgentResponse:
    """Plan the tools with Gemini and save successful requests and responses in MongoDB.
    Use English and avoid personal details. Include order for duration estimates.
    """
    return await run_agent(app, body)
