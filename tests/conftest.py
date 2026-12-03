from dotenv import load_dotenv

load_dotenv()  # the MySQL tests read DB_* from .env (src.config no longer does it at import)
