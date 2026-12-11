from app.database import Base, engine
from app.models.user import User

# Create database tables
Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")