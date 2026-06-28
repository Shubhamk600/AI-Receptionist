from config import get_settings

settings = get_settings()

print(type(settings))
print(settings)
print(settings.model_dump())