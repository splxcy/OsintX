from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from database import Base, engine
from routers import auth_router, breaches, username, github, domain, ai, ip_asn, web_recon, history

Base.metadata.create_all(bind=engine)

app = FastAPI(title="OsintX")

app.include_router(auth_router.router)
app.include_router(breaches.router)
app.include_router(username.router)
app.include_router(github.router)
app.include_router(domain.router)
app.include_router(ai.router)
app.include_router(ip_asn.router)
app.include_router(web_recon.router)
app.include_router(history.router)

app.mount("/", StaticFiles(directory="static", html=True), name="static")
