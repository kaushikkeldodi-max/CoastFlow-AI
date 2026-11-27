"""API Router package for CoastFlow AI.

Provides the ETA delay prediction endpoint and demand forecasting endpoint.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..models.eta_predictor import predict_delay
from ..models.demand_forecast import get_forecast_json

router = APIRouter()

class EtaRequest(BaseModel):
    vessel_id: int

@router.post("/api/predict/eta")
async def predict_eta(request: EtaRequest):
    try:
        result = predict_delay(request.vessel_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/forecast/demand/{warehouse_id}")
async def get_demand_forecast(warehouse_id: int):
    try:
        return get_forecast_json(warehouse_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))