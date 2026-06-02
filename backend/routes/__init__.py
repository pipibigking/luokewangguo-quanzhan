from routes.pets import router as pets_router
from routes.messages import router as messages_router
from routes.admin import router as admin_router
from routes.settings import router as settings_router
from routes.upload import router as upload_router

routers = [pets_router, messages_router, admin_router, settings_router, upload_router]
