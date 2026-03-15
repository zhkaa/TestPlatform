from backend.app import create_app

# Создаём экземпляр приложения
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)