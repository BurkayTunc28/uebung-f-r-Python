from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlmodel import Field, Relationship, Session, SQLModel, create_engine, select

class UserBase(SQLModel):
    email: str = Field(index=True, unique=True)


class User(UserBase, table=True):
    id: int = Field(default=None, primary_key=True)
    password: str
    posts: list["Post"] = Relationship(back_populates="user")
    comments: list["Comment"] = Relationship(back_populates="user")

class UserCreate(UserBase):
    password: str

class UserPublic(UserBase):
    id: int
    posts: list["PostBase"] = []
    comments: list["CommentBase"] = []

class PostBase(SQLModel):
    title: str
    content: str

class Post(PostBase, table=True):
    id: int = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    user: User | None = Relationship(back_populates="posts")
    comments: list["Comment"] = Relationship(back_populates="post")
    
class PostCreate(PostBase):
    user_id: int

class PostPublic(PostBase):
    id: int
    user: UserBase
    comments: list["CommentBase"] = []

class CommentBase(SQLModel):
    content: str

class Comment(CommentBase, table=True):
    id: int = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id")
    post: Post | None = Relationship(back_populates="comments")
    user_id: int = Field(foreign_key="user.id")
    user: User | None = Relationship(back_populates="comments")

class CommentCreate(CommentBase):
    post_id: int
    user_id: int

class CommentPublic(CommentBase):
    id: int
    post: PostBase
    user: UserBase


sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

@asynccontextmanager
async def lifespan(app: FastAPI):
   create_db_and_tables()
   yield

app = FastAPI(lifespan=lifespan)

@app.post("/users/")
def create_user(user: UserCreate, session: SessionDep) -> UserPublic:
    db_user = User.model_validate(user)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


@app.get("/users/")
def get_users(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> list[UserPublic]:
    users = session.exec(select(User).offset(offset).limit(limit)).all()
    return users

@app.delete("/users/{user_id}")
def delete_user(user_id: int, session: SessionDep):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    session.delete(user)
    session.commit()
    return {"ok": True}

@app.post("/posts/")
def create_post(post: PostCreate, session: SessionDep) -> PostPublic:
    db_post = Post.model_validate(post)
    session.add(db_post)
    session.commit()
    session.refresh(db_post)
    return db_post


@app.get("/posts/")
def get_posts(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> list[PostPublic]:
    posts = session.exec(select(Post).offset(offset).limit(limit)).all()
    return posts

@app.delete("/posts/{post_id}")
def delete_post(post_id: int, session: SessionDep):
    post = session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    session.delete(post)
    session.commit()
    return {"ok": True}

@app.post("/comments/")
def create_comment(comment: CommentCreate, session: SessionDep) -> CommentPublic:
    db_comment = Comment.model_validate(comment)
    session.add(db_comment)
    session.commit()
    session.refresh(db_comment)
    return db_comment

@app.get("/comments/")
def get_comments(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> list[CommentPublic]:
    comments = session.exec(select(Comment).offset(offset).limit(limit)).all()
    return comments

@app.delete("/comments/{comment_id}")
def delete_comment(comment_id: int, session: SessionDep):
    comment = session.get(Comment, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    session.delete(comment)
    session.commit()
    return {"ok": True}
