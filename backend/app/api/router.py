from fastapi import APIRouter
from app.imports.note_ocr import router as note_ocr_router
from app.imports.public_note import router as public_note_router

from app.api.routes.intent import router as intent_router
from app.api.routes.itinerary import router as itinerary_router
from app.api.routes.trip_compiler import router as trip_compiler_router
from app.api.routes.trips import router as trips_router

api_router = APIRouter()
api_router.include_router(intent_router)
api_router.include_router(itinerary_router)
api_router.include_router(trip_compiler_router)
api_router.include_router(trips_router)
api_router.include_router(note_ocr_router)
api_router.include_router(public_note_router)
