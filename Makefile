.PHONY: install run test lint clean

install:
	python3 -m pip install -r requirements.txt

run:
	python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	python3 -m pytest tests/ -v

lint:
	python3 -m py_compile app/main.py
	python3 -m py_compile app/config.py
	python3 -m py_compile app/database.py
	python3 -m py_compile app/models/user.py
	python3 -m py_compile app/models/room.py
	python3 -m py_compile app/models/message.py
	python3 -m py_compile app/schemas/user.py
	python3 -m py_compile app/schemas/room.py
	python3 -m py_compile app/schemas/message.py
	python3 -m py_compile app/routers/auth.py
	python3 -m py_compile app/routers/rooms.py
	python3 -m py_compile app/routers/messages.py
	python3 -m py_compile app/services/auth.py
	python3 -m py_compile app/services/chat.py
	python3 -m py_compile app/websocket/manager.py
	@echo "All files compile successfully."

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	find . -type f -name "*.pyc" -delete 2>/dev/null; true
	rm -f *.db
	rm -rf .pytest_cache htmlcov .coverage
