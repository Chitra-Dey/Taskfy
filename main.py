from fastapi import FastAPI,Depends,HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db,create_db
from app.schemas import User,Token,UserinDB,UserIn,Task,UpdateTask,CreateTask
from app.security import EXPIRE,hash_password,pwd_context,create_token
from app.auth import get_current_user,get_user
from datetime import timedelta
from sqlmodel import select
from typing import List
import uuid


app=FastAPI(title="Taskfy")
@app.on_event('startup')
def create_db_tables():
    create_db()

@app.post("/register", response_model=UserinDB,tags=["user_auth"])
def register(user_in: UserIn, session: Session = Depends(get_db)):
    db_user = get_user(session, username=user_in.username)
    if db_user:
        raise HTTPException(status_code=400, detail="username already registered")

    db_user = session.query(User).filter(User.email == user_in.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="email already registered")

    hashed_password = hash_password(user_in.password)
    db_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hashed_password,
    )
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


@app.post("/token",response_model=Token,tags=["user_auth"])
def login_for_access_token(
    form_data:OAuth2PasswordRequestForm=Depends(),session:Session=Depends(get_db),) -> Token:
    user = get_user(session,username=form_data.username)

    if not user or not pwd_context.verify(form_data.password,user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=EXPIRE)
    access_token = create_token(
        data={"sub": user.username}, expire=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")


@app.get('/conversation',tags=["user_auth"])
def read_conversation( current_user:UserinDB=Depends(get_current_user)):
    return current_user.username





@app.post("/create_task",response_model=Task, status_code=status.HTTP_201_CREATED, tags=['Task'])
def task_create(task:CreateTask,current_user:UserinDB=Depends(get_current_user),session: Session = Depends(get_db)):
    print(dict(task))
    new_task = Task(**task.dict())
    session.add(new_task)
    session.commit()
    session.refresh(new_task)
    return new_task


@app.post("/show_task",response_model=List[Task],status_code=status.HTTP_201_CREATED,tags=['Task'])
def show_task(current_user:UserinDB=Depends(get_current_user),session: Session = Depends(get_db)):
    task = session.exec(select(Task)).all()
    return task

@app.delete("/delete_task/{id}",response_model=Task,status_code=status.HTTP_201_CREATED,tags=['Task'])
def delete_task(id:uuid.UUID,current_user:UserinDB=Depends(get_current_user),session:Session=Depends(get_db)):
    task = session.get(Task, id)
    if not task:
        raise HTTPException(status_code=404, detail='task not found')
    session.delete(task)
    session.commit()
    return task


@app.put('/update/{id}',response_model=Task,tags=['Task'])
def update_student(id:uuid.UUID,task_data:UpdateTask,current_user:UserinDB=Depends(get_current_user),session:Session=Depends(get_db)):
    task=session.get(Task,id)

    if not task:
        raise HTTPException(status_code=404, detail="Not found")
    if task_data.title is not None:
        task.title=task_data.title
    if task_data.description is not None:
        task.description=task_data.description

    session.add(task)
    session.commit()
    session.refresh(task)
    return task