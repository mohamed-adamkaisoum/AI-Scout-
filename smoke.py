from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py").run(timeout=20)
for page in app.radio[0].options:
    app.radio[0].set_value(page).run()
    print(page, list(app.exception))
    assert not app.exception
