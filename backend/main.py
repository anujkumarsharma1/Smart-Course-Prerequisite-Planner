from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from graph import CourseGraph
from database import get_progress, get_user_by_id, initialize_db, set_progress
from auth import router as auth_router


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    yield


app = FastAPI(title="Pathwise Course Planner", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)


def build_graph():
    graph = CourseGraph()

    graph.add_course("programming", "Programming Basics")
    graph.add_course("c", "C Programming", ["programming"])
    graph.add_course("cpp", "C++ Programming", ["c"])
    graph.add_course("python", "Python Programming", ["programming"])
    graph.add_course("oop", "Object-Oriented Programming", ["cpp"])
    graph.add_course("dsa", "Data Structures", ["programming"])
    graph.add_course("linkedlist", "Linked Lists", ["dsa"])
    graph.add_course("stacksqueues", "Stacks and Queues", ["dsa"])
    graph.add_course("treesgraphs", "Trees and Graphs", ["dsa"])
    graph.add_course("algorithms", "Algorithms", ["dsa"])
    graph.add_course("searchsort", "Searching and Sorting", ["algorithms"])
    graph.add_course("dp", "Dynamic Programming", ["algorithms"])

    graph.add_course("htmlcss", "HTML and CSS", ["programming"])
    graph.add_course("javascript", "JavaScript", ["htmlcss"])
    graph.add_course("frontend", "Frontend Development", ["javascript"])
    graph.add_course("database", "Database Management", ["programming"])
    graph.add_course("backend", "Backend Development", ["javascript", "database"])
    graph.add_course("fullstack", "Full-Stack Development", ["frontend", "backend"])

    graph.add_course("mathai", "Mathematics for AI", ["programming"])
    graph.add_course("statistics", "Statistics for Data Science", ["mathai"])
    graph.add_course("ml", "Machine Learning", ["python", "statistics"])
    graph.add_course("deeplearning", "Deep Learning", ["ml"])
    graph.add_course("nlp", "Natural Language Processing", ["ml"])
    graph.add_course("ai", "Advanced AI", ["deeplearning", "algorithms"])

    graph.add_course("coa", "Computer Organization", ["programming"])
    graph.add_course("os", "Operating Systems", ["coa", "dsa"])
    graph.add_course("networks", "Computer Networks", ["programming"])
    graph.add_course("dbms", "Database Systems", ["database"])
    graph.add_course("cloud", "Cloud Computing", ["networks", "os"])
    graph.add_course("cybersecurity", "Cybersecurity", ["networks", "os"])

    return graph


course_graph = build_graph()


@app.get("/health")
def health():
    return {"status": "running"}


@app.get("/courses")
def get_courses():
    return course_graph.get_courses()


@app.get("/roadmap")
def get_roadmap():
    try:
        return course_graph.get_learning_order()
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/graph")
def get_graph():
    edges = []

    for prerequisite, courses in course_graph.graph.items():
        for course in courses:
            edges.append({
                "from": prerequisite,
                "to": course
            })

    return {
        "nodes": course_graph.get_courses(),
        "edges": edges,
        "has_cycle": course_graph.detect_cycle()
    }


@app.post("/plan")
def generate_plan(data: dict):
    target = data.get("target_course")

    try:
        return course_graph.get_prerequisite_path(target)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.get("/progress/{user_id}")
def read_progress(user_id: int):
    if get_user_by_id(user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")

    return {"completed_courses": get_progress(user_id)}


@app.post("/progress/{user_id}")
def save_progress(user_id: int, data: dict):
    if get_user_by_id(user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")

    completed_courses = data.get("completed_courses", [])

    if not isinstance(completed_courses, list) or not all(
        isinstance(course_id, str) for course_id in completed_courses
    ):
        raise HTTPException(
            status_code=400,
            detail="completed_courses must be a list of course IDs"
        )

    set_progress(user_id, completed_courses)
    return {"completed_courses": get_progress(user_id)}


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
