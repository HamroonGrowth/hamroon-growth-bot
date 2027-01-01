from dotenv import load_dotenv
load_dotenv()
from app import app, init_db
import os
init_db()
app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=False)
