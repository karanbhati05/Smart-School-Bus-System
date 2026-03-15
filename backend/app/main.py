from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, engine
from .routes import attendance, cctv, dashboard, location


Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(dashboard.router)
app.include_router(attendance.router, prefix="/api/attendance", tags=["attendance"])
app.include_router(location.router, prefix="/api/location", tags=["location"])
app.include_router(cctv.router, prefix="/api/cctv", tags=["cctv"])
