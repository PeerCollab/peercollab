from pydantic import BaseModel


class ProjectMemberRoleUpdate(BaseModel):
    new_role: str