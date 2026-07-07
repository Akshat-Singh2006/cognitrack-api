from fastapi import FastAPI

# initialize the application state.
app = FastAPI()

# define the get endpoint using a decorator
@app.get("/test")
def read_test():
    # return a python dictionary (FastAPI converts this to JSON)
    return {"message": "My Server is alive!"}