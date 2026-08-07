# Prompt Logs

Both features were each delivered through **multiple comprehensive prompts** (full
spec: data model, storage, backend routes, frontend, README/docs ask). The
entries below break those prompts into their three natural asks
(data/backend, storage, frontend).

## Feature: Overdue Date Filter

**Prompt 1 — Decision Table & validation**
You are a senior backend & frontend developer helping me building my learning project Task Tracker. 

Context: 
I built a Kanban-style Task Tracker application with a Python/FastAPI backend and a simple web frontend. 
Now I want to add the following feature to enhance the functionality of my Task Tracker application:
- Task comments

Expected backend work:
Add comment model or task comment list. Support list/add/delete comment behavior with non-blank text validation and not-found handling.

Expected frontend work:
Add a comments section in the edit modal or a small task detail area. Show comment count on cards if useful.

Tests to include:
Add comment, reject blank comment, list comments for a task, delete comment, 404 for missing task/comment.

Constraints: 
- DO NOT add additional  databases, ORMs, or logging. 

Output format: 
Return a table with columns: Decision, Why it matters, Suggested default, Assumption to verify. 

AI returned: 
| Decision                              | Why it matters                                                                          | Suggested default                                                                                                                     | Assumption to verify                                                                                                   |
| ------------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **Due date field type**               | Defines how dates are validated and compared.                                           | Use an optional **`due_date: date \| None`** (ISO 8601 `YYYY-MM-DD`) in the existing Pydantic models.                                 | Verify that due dates do not require a time-of-day (deadline is the entire day).                                       |
| **Validation on create/update**       | Ensures consistent data regardless of whether a task is created or edited.              | Reuse the existing create/update models and validate `due_date` only when provided. Accept `null` as "no due date".                   | Verify whether users should be allowed to remove an existing due date by sending `null`.                               |
| **Storage format**                    | Prevents inconsistencies between frontend and backend.                                  | Store dates in ISO format (`YYYY-MM-DD`).                                                                                             | Verify that the frontend will also send and display ISO dates consistently.                                            |
| **Overdue calculation location**      | Avoids duplicated business logic and keeps filtering consistent.                        | Compute **`overdue` in the backend** whenever tasks are returned. A task is overdue when `due_date < today` **and** `status != Done`. | Verify that completed tasks should never be considered overdue, even if their due date has passed.                     |
| **Overdue API response**              | Simplifies frontend rendering and avoids repeating date comparison logic in JavaScript. | Include a computed boolean field (e.g., `overdue`) in the response model without storing it.                                          | Verify that adding a computed response field is acceptable without changing persistence.                               |
| **Overdue query filter**              | Allows users to quickly focus on overdue work.                                          | Add an optional query parameter such as `overdue=true` to the existing list endpoint and return only overdue tasks when specified.    | Verify whether `overdue=false` should explicitly return only non-overdue tasks or simply behave the same as no filter. |
| **Interaction with existing filters** | Determines how multiple filters behave together.                                        | Apply the overdue filter in combination with existing status and priority filters using logical **AND**.                              | Verify that combined filtering (e.g., `status=InProgress&priority=High&overdue=true`) is the expected behavior.        |
| **Frontend due date input**           | Provides a consistent way for users to enter dates.                                     | Add an HTML date picker to the existing create/edit task modal and make it optional.                                                  | Verify browser support requirements if older browsers need to be supported.                                            |
| **Task card display**                 | Makes deadlines visible without opening the task.                                       | Display the due date when present. If `overdue == true`, show a prominent **Overdue** pill/badge on the card.                         | Verify whether the due date should still be displayed alongside the overdue badge.                                     |
| **Overdue visual styling**            | Helps users identify overdue work at a glance.                                          | Use a clearly distinguishable badge (for example, a red "Overdue" pill) while keeping the existing card layout unchanged.             | Verify whether additional visual emphasis (such as card border or background color) is desired.                        |
| **Tasks without a due date**          | Prevents ambiguity in filtering and display.                                            | Display no due date and never mark these tasks as overdue.                                                                            | Verify that tasks without a due date should be excluded from the overdue filter results.                               |
| **Definition of "today"**             | Ensures consistent overdue calculations across backend and frontend.                    | Compare using the backend server's current local date, treating a task as overdue only after its due date has passed.                 | Verify that server local time is acceptable and that no time zone handling is required for this learning project.      |

**Accepted as-is.**

**Prompt 2 — User Stories**

*Weak prompt (first attempt):*
> "Generate user stories for my overdue date filter feature in my Task Tracker application."

This is weak: no user-role constraint, no output format, no example to
match structure/quality against, no explicit scope boundary (nothing
stopping the model from inventing login/notifications/mobile stories), and
no instruction to include a failure case. Rerunning it verbatim twice could
plausibly produce two structurally different story sets.

*Rewritten (stronger) prompt actually used:*
Generate user stories for the "Due dates + overdue filter" feature in the same format and quality as this example.

Example: 
Story: 
As a team member, I want to create a task so that I can track work. 
Acceptance Criteria: 
- Title is required; missing or blank title returns HTTP 422. 
- Description is optional. 
- A created task appears in the task list with status, priority, and assignee.  

Now generate five more stories in the same format.  

Constraints: 
- Use "team member" as the user role. 
- Do not mention login, authentication, user accounts, admin roles, notifications, mobile, or real-time updates. 
- Include at least one failure case across the generated stories.  

Output format: 
Return each story with Story and Acceptance Criteria headings. 

AI returned: 
| ID        | Story                                                                                                                                   | Acceptance Criteria                                                                                                                                                                                                                                                                       | Notes / Assumptions                                                                   |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| **US-09** | **As a team member, I want to assign an optional due date when creating a task so that I can track when the work should be completed.** | 1. A due date may be provided when creating a task.<br>2. The due date is optional; a task can be created without one.<br>3. If provided, the due date is stored and displayed with the task.                                                                                             | Due dates use the ISO date format (`YYYY-MM-DD`). No time-of-day is stored.           |
| **US-10** | **As a team member, I want to update a task's due date so that I can keep deadlines accurate as work changes.**                         | 1. I can add, change, or remove the due date of an existing task.<br>2. After a successful update, the new due date is displayed in the task list.<br>3. If the provided due date is not a valid date, the API returns **HTTP 422** and the task is not updated.                          | Assumes removing a due date is supported by setting it to `null` or leaving it empty. |
| **US-11** | **As a team member, I want overdue tasks to be clearly identified so that I can quickly recognize work that requires attention.**       | 1. A task is considered overdue when its due date is earlier than the current date and its status is not **Done**.<br>2. Overdue tasks display a clear visual indicator in the task list.<br>3. Tasks with status **Done** are never shown as overdue, even if their due date has passed. | Assumes overdue status is computed automatically and is not stored.                   |
| **US-12** | **As a team member, I want to filter tasks by overdue status so that I can focus on work that requires immediate attention.**           | 1. When the overdue filter is enabled, only overdue tasks are displayed.<br>2. The overdue filter can be used together with the existing status and priority filters.<br>3. Tasks without a due date are not included in the overdue filter results.                                      | Assumes multiple filters are combined using logical **AND**.                          |
| **US-13** | **As a team member, I want tasks without a due date to remain valid so that I can track work that does not have a deadline.**           | 1. A task without a due date can be created and updated successfully.<br>2. Tasks without a due date do not display an overdue indicator.<br>3. Tasks without a due date are excluded when the overdue filter is applied.                                                                 | Due date is optional for all tasks.                                                   |


**Prompt 3 — Project Architecture**
You are a senior backend & frontend developer helping me building my learning project Task Tracker.  

Context: 
I am building a Task Tracker application with a Python/FastAPI backend and a simple web frontend.  

Reviewed requirements: 
| ID        | Story                                                                                                                                   | Acceptance Criteria                                                                                                                                                                                                                                                                       | Notes / Assumptions                                                                   |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| **US-09** | **As a team member, I want to assign an optional due date when creating a task so that I can track when the work should be completed.** | 1. A due date may be provided when creating a task.<br>2. The due date is optional; a task can be created without one.<br>3. If provided, the due date is stored and displayed with the task.                                                                                             | Due dates use the ISO date format (`YYYY-MM-DD`). No time-of-day is stored.           |
| **US-10** | **As a team member, I want to update a task's due date so that I can keep deadlines accurate as work changes.**                         | 1. I can add, change, or remove the due date of an existing task.<br>2. After a successful update, the new due date is displayed in the task list.<br>3. If the provided due date is not a valid date, the API returns **HTTP 422** and the task is not updated.                          | Assumes removing a due date is supported by setting it to `null` or leaving it empty. |
| **US-11** | **As a team member, I want overdue tasks to be clearly identified so that I can quickly recognize work that requires attention.**       | 1. A task is considered overdue when its due date is earlier than the current date and its status is not **Done**.<br>2. Overdue tasks display a clear visual indicator in the task list.<br>3. Tasks with status **Done** are never shown as overdue, even if their due date has passed. | Assumes overdue status is computed automatically and is not stored.                   |
| **US-12** | **As a team member, I want to filter tasks by overdue status so that I can focus on work that requires immediate attention.**           | 1. When the overdue filter is enabled, only overdue tasks are displayed.<br>2. The overdue filter can be used together with the existing status and priority filters.<br>3. Tasks without a due date are not included in the overdue filter results.                                      | Assumes multiple filters are combined using logical **AND**.                          |
| **US-13** | **As a team member, I want tasks without a due date to remain valid so that I can track work that does not have a deadline.**           | 1. A task without a due date can be created and updated successfully.<br>2. Tasks without a due date do not display an overdue indicator.<br>3. Tasks without a due date are excluded when the overdue filter is applied.                                                                 | Due date is optional for all tasks.                                                   |


Constraints: 
- This is a learning project, not production software. 
- The backend must use Python, FastAPI, and Pydantic for validation. 
- I want a REST API backend and a separate simple web frontend. 
- Keep the tech stack simple, well-documented, and easy to run locally. 
- No authentication or multi-tenancy. 
- Do not suggest microservices, Docker, cloud deployment, or production database setup.  

Task: 
Propose two different lightweight architectures: 
- Option A should be the simplest local-storage approach appropriate for a first learning project. 
- Option B may use a lightweight local database approach if it improves realism without overcomplicating the project.  
For each option, provide: 
1. Tech stack and data storage choice 
2. Folder structure 
3. Data model sketch with Pydantic fields and constraints 
4. Three trade-offs compared to the other option  

Output format: 
Return Option A and Option B in clearly separated sections. Do not choose for me.

AI returned:
2 architecture options were proposed, and I selected **Option A** for its simplicity and suitability for a first learning project. The decision was based on the following trade-offs:
1. **Simplicity vs. Realism**: Option A uses in-memory storage, which is simpler to implement and understand, while Option B uses SQLite for more realistic data persistence.
2. **Setup and Dependencies**: Option A requires no additional dependencies or setup, making it easier to run locally, whereas Option B requires installing and configuring SQLite.
3. **Data Persistence**: Option A's in-memory storage means data is lost on server restart, which is acceptable for a learning project, while Option B provides persistent storage, which is more realistic but adds complexity.


## Feature: Task Comments

**Prompt 1 — Decision Table & validation**
You are a senior backend & frontend developer helping me building my learning project Task Tracker. 

Context: 
I built a Kanban-style Task Tracker application with a Python/FastAPI backend and a simple web frontend. 
Now I want to add the following feature to enhance the functionality of my Task Tracker application:
- Task comments

Expected backend work:
Add comment model or task comment list. Support list/add/delete comment behavior with non-blank text validation and not-found handling.

Expected frontend work:
Add a comments section in the edit modal or a small task detail area. Show comment count on cards if useful.

Tests to include:
Add comment, reject blank comment, list comments for a task, delete comment, 404 for missing task/comment.

Constraints: 
- DO NOT add additional  databases, ORMs, or logging. 

Output format: 
Return a table with columns: Decision, Why it matters, Suggested default, Assumption to verify. 

AI returned: 
| Decision                        | Why it matters                                                                         | Suggested default                                                                                                                                                                                      | Assumption to verify                                                                                 |
| ------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| **Comment storage model**       | Determines how comments are associated with tasks while keeping the data model simple. | Store comments as a **list within each task** (e.g., `task.comments`) instead of creating a separate persistence model.                                                                                | Verify that comments belong exclusively to a single task and do not need to be shared.               |
| **Comment data structure**      | Defines the minimum information needed for each comment.                               | Each comment contains: `id`, `text`, and `created_at`.                                                                                                                                                 | Verify whether displaying the creation timestamp in the UI is desired or if it is only for ordering. |
| **Comment text validation**     | Prevents storing empty or meaningless comments.                                        | Trim leading/trailing whitespace before validation. If the text is empty after trimming, return **HTTP 422** with a clear validation message (e.g., `"Comment text is required and cannot be blank"`). | Verify that there is no maximum comment length requirement for this learning project.                |
| **Comment identifiers**         | Allows comments to be listed and deleted individually.                                 | Generate a unique integer `id` within each task's comment list.                                                                                                                                        | Verify that comment IDs only need to be unique per task, not globally.                               |
| **Add comment behavior**        | Defines how new comments are created.                                                  | Add a new comment to the end of the task's comment list and return the created comment.                                                                                                                | Verify that comments should always appear in chronological order (oldest first).                     |
| **List comments behavior**      | Supports displaying all comments for a task.                                           | Return the task's comments ordered by creation time (oldest first). Return an empty list if no comments exist.                                                                                         | Verify that pagination is unnecessary due to the expected small number of comments.                  |
| **Delete comment behavior**     | Allows users to remove comments when needed.                                           | Delete the specified comment from the task's comment list and return a success response.                                                                                                               | Verify that permanent deletion is acceptable and no soft-delete is required.                         |
| **Missing task handling**       | Ensures consistent API behavior when the requested task does not exist.                | Return **HTTP 404** when adding, listing, or deleting comments for a task that does not exist.                                                                                                         | Verify that the existing API already uses HTTP 404 for missing tasks.                                |
| **Missing comment handling**    | Prevents ambiguous deletion behavior.                                                  | Return **HTTP 404** when attempting to delete a comment that does not exist within the specified task.                                                                                                 | Verify that comment lookup is always scoped to the selected task.                                    |
| **Frontend comment location**   | Determines where users interact with comments without adding new screens.              | Add a **Comments** section to the existing **Edit Task** modal.                                                                                                                                        | Verify that a separate task details view is not planned.                                             |
| **Comment display**             | Improves readability and usability.                                                    | Display comments in chronological order, showing the comment text and creation date/time.                                                                                                              | Verify whether timestamps should be shown in local browser time or as stored by the backend.         |
| **Adding comments in the UI**   | Provides a straightforward workflow.                                                   | Include a multiline text box and an **Add Comment** button in the Comments section. Refresh the comment list after a successful addition.                                                              | Verify whether pressing **Enter** should submit the comment or only insert a new line.               |
| **Deleting comments in the UI** | Completes comment management.                                                          | Display a delete action next to each comment. Remove the comment from the list after successful deletion.                                                                                              | Verify whether a confirmation dialog is desired before deletion.                                     |
| **Comment count on task cards** | Gives users a quick indication of task discussion activity.                            | Display a small comment count badge (e.g., 💬 3) on each task card when the count is greater than zero.                                                                                                | Verify whether cards with zero comments should hide the badge or display `0`.                        |
| **Testing scope**               | Ensures all required behaviors are verified.                                           | Include tests for: add comment, reject blank comment (HTTP 422), list comments for a task, delete comment, HTTP 404 for missing task, and HTTP 404 for missing comment.                                | Verify that existing test conventions (e.g., pytest structure) should be followed.                   |


**Prompt 2 — User Stories**
Generate user stories for the "Task comments" feature in the same format and quality as this example.

Decisions Table:
| Decision                        | Why it matters                                                                         | Suggested default                                                                                                                                                                                      | Assumption to verify                                                                                 |
| ------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| **Comment storage model**       | Determines how comments are associated with tasks while keeping the data model simple. | Store comments as a **list within each task** (e.g., `task.comments`) instead of creating a separate persistence model.                                                                                | Verify that comments belong exclusively to a single task and do not need to be shared.               |
| **Comment data structure**      | Defines the minimum information needed for each comment.                               | Each comment contains: `id`, `text`, and `created_at`.                                                                                                                                                 | Verify whether displaying the creation timestamp in the UI is desired or if it is only for ordering. |
| **Comment text validation**     | Prevents storing empty or meaningless comments.                                        | Trim leading/trailing whitespace before validation. If the text is empty after trimming, return **HTTP 422** with a clear validation message (e.g., `"Comment text is required and cannot be blank"`). | Verify that there is no maximum comment length requirement for this learning project.                |
| **Comment identifiers**         | Allows comments to be listed and deleted individually.                                 | Generate a unique integer `id` within each task's comment list.                                                                                                                                        | Verify that comment IDs only need to be unique per task, not globally.                               |
| **Add comment behavior**        | Defines how new comments are created.                                                  | Add a new comment to the end of the task's comment list and return the created comment.                                                                                                                | Verify that comments should always appear in chronological order (oldest first).                     |
| **List comments behavior**      | Supports displaying all comments for a task.                                           | Return the task's comments ordered by creation time (oldest first). Return an empty list if no comments exist.                                                                                         | Verify that pagination is unnecessary due to the expected small number of comments.                  |
| **Delete comment behavior**     | Allows users to remove comments when needed.                                           | Delete the specified comment from the task's comment list and return a success response.                                                                                                               | Verify that permanent deletion is acceptable and no soft-delete is required.                         |
| **Missing task handling**       | Ensures consistent API behavior when the requested task does not exist.                | Return **HTTP 404** when adding, listing, or deleting comments for a task that does not exist.                                                                                                         | Verify that the existing API already uses HTTP 404 for missing tasks.                                |
| **Missing comment handling**    | Prevents ambiguous deletion behavior.                                                  | Return **HTTP 404** when attempting to delete a comment that does not exist within the specified task.                                                                                                 | Verify that comment lookup is always scoped to the selected task.                                    |
| **Frontend comment location**   | Determines where users interact with comments without adding new screens.              | Add a **Comments** section to the existing **Edit Task** modal.                                                                                                                                        | Verify that a separate task details view is not planned.                                             |
| **Comment display**             | Improves readability and usability.                                                    | Display comments in chronological order, showing the comment text and creation date/time.                                                                                                              | Verify whether timestamps should be shown in local browser time or as stored by the backend.         |
| **Adding comments in the UI**   | Provides a straightforward workflow.                                                   | Include a multiline text box and an **Add Comment** button in the Comments section. Refresh the comment list after a successful addition.                                                              | Verify whether pressing **Enter** should submit the comment or only insert a new line.               |
| **Deleting comments in the UI** | Completes comment management.                                                          | Display a delete action next to each comment. Remove the comment from the list after successful deletion.                                                                                              | Verify whether a confirmation dialog is desired before deletion.                                     |
| **Comment count on task cards** | Gives users a quick indication of task discussion activity.                            | Display a small comment count badge (e.g., 💬 3) on each task card when the count is greater than zero.                                                                                                | Verify whether cards with zero comments should hide the badge or display `0`.                        |
| **Testing scope**               | Ensures all required behaviors are verified.                                           | Include tests for: add comment, reject blank comment (HTTP 422), list comments for a task, delete comment, HTTP 404 for missing task, and HTTP 404 for missing comment.                                | Verify that existing test conventions (e.g., pytest structure) should be followed.                   |


Example: 
Story: 
As a team member, I want to create a task so that I can track work. 
Acceptance Criteria: 
- Title is required; missing or blank title returns HTTP 422. 
- Description is optional. 
- A created task appears in the task list with status, priority, and assignee.  

Now generate five more stories in the same format.  

Constraints: 
- Use "team member" as the user role. 
- Do not mention login, authentication, user accounts, admin roles, notifications, mobile, or real-time updates. 
- Include at least one failure case across the generated stories.  

Output format: 
Return a table with each story having Story and Acceptance Criteria headings.

AI returned: 
| ID        | Story                                                                                                                                                    | Acceptance Criteria                                                                                                                                                                                                                                                                                                                                                 |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **US-14** | **Story:**<br>As a **team member**, I want to add comments to a task so that I can record updates, notes, or decisions related to the work.              | - I can add a comment to an existing task.<br>- Comment text is trimmed before validation and storage.<br>- If the comment text is empty or contains only whitespace after trimming, the API returns **HTTP 422** with the detail message **"Comment text is required and cannot be blank"**.<br>- A successfully added comment appears in the task's comment list. |
| **US-15** | **Story:**<br>As a **team member**, I want to view all comments for a task so that I can understand the task's history and discussions.                  | - Viewing comments for a task returns all associated comments.<br>- Comments are displayed in chronological order (oldest first).<br>- If a task has no comments, an empty list is returned.<br>- If the task does not exist, the API returns **HTTP 404**.                                                                                                         |
| **US-16** | **Story:**<br>As a **team member**, I want to delete a comment from a task so that I can remove comments that are no longer needed.                      | - I can delete an existing comment from a task.<br>- After successful deletion, the comment no longer appears in the task's comment list.<br>- If the specified comment does not exist for the selected task, the API returns **HTTP 404**.<br>- If the task does not exist, the API returns **HTTP 404**.                                                          |
| **US-17** | **Story:**<br>As a **team member**, I want to view and manage comments within the task edit screen so that I can work with task details in one place.    | - The task edit modal includes a **Comments** section.<br>- Existing comments display their text and creation date/time in chronological order.<br>- The Comments section allows adding a new comment and deleting an existing comment without leaving the task edit screen.                                                                                        |
| **US-18** | **Story:**<br>As a **team member**, I want to see the number of comments on each task card so that I can quickly identify tasks with ongoing discussion. | - Task cards display a comment count when one or more comments exist.<br>- The comment count is updated after a comment is added or deleted.<br>- Task cards with no comments do not display a comment count badge.                                                                                                                                                 |


**Prompt 3 — Project Architecture**
You are a senior backend & frontend developer helping me building my learning project Task Tracker.  

Context: 
I am building a Task Tracker application with a Python/FastAPI backend and a simple web frontend.  

Reviewed requirements: 
| ID        | Story                                                                                                                                                    | Acceptance Criteria                                                                                                                                                                                                                                                                                                                                                 |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **US-14** | **Story:**<br>As a **team member**, I want to add comments to a task so that I can record updates, notes, or decisions related to the work.              | - I can add a comment to an existing task.<br>- Comment text is trimmed before validation and storage.<br>- If the comment text is empty or contains only whitespace after trimming, the API returns **HTTP 422** with the detail message **"Comment text is required and cannot be blank"**.<br>- A successfully added comment appears in the task's comment list. |
| **US-15** | **Story:**<br>As a **team member**, I want to view all comments for a task so that I can understand the task's history and discussions.                  | - Viewing comments for a task returns all associated comments.<br>- Comments are displayed in chronological order (oldest first).<br>- If a task has no comments, an empty list is returned.<br>- If the task does not exist, the API returns **HTTP 404**.                                                                                                         |
| **US-16** | **Story:**<br>As a **team member**, I want to delete a comment from a task so that I can remove comments that are no longer needed.                      | - I can delete an existing comment from a task.<br>- After successful deletion, the comment no longer appears in the task's comment list.<br>- If the specified comment does not exist for the selected task, the API returns **HTTP 404**.<br>- If the task does not exist, the API returns **HTTP 404**.                                                          |
| **US-17** | **Story:**<br>As a **team member**, I want to view and manage comments within the task edit screen so that I can work with task details in one place.    | - The task edit modal includes a **Comments** section.<br>- Existing comments display their text and creation date/time in chronological order.<br>- The Comments section allows adding a new comment and deleting an existing comment without leaving the task edit screen.                                                                                        |
| **US-18** | **Story:**<br>As a **team member**, I want to see the number of comments on each task card so that I can quickly identify tasks with ongoing discussion. | - Task cards display a comment count when one or more comments exist.<br>- The comment count is updated after a comment is added or deleted.<br>- Task cards with no comments do not display a comment count badge.                                                                                                                                                 |


Constraints: 
- This is a learning project, not production software. 
- The backend must use Python, FastAPI, and Pydantic for validation. 
- I want a REST API backend and a separate simple web frontend. 
- Keep the tech stack simple, well-documented, and easy to run locally. 
- No authentication or multi-tenancy. 
- Do not suggest microservices, Docker, cloud deployment, or production database setup.  

Task: 
Propose a lightweight architecture: 
- should be the simplest local-storage approach appropriate for a first learning project. 
For each option, provide: 
1. Tech stack and data storage choice 
2. Data model sketch with Pydantic fields and constraints 

Output format: 
Return the proposed architecture in a clearly separated way. Do not write code.

AI returned: 
1 architecture option was proposed as requested, focusing on a lightweight local-storage approach suitable for a first learning project.

## Feature: Docker Containerization

Unlike the two feature logs above (each delivered as a separate prompt
sent to a chat tool, then implemented by hand), this feature was built
directly through a live Claude Code session. The prompts below are the
actual user turns from that conversation, quoted as sent — not a separate
planning step written up afterward.

**Prompt 1 — Initial Dockerfile request**
> Create a Dockerfile and .dockerignore for the Module 4 Task Tracker.
> Project context: Python 3.11 FastAPI app. App command should run
> uvicorn app.main:app --host 0.0.0.0 --port 8000. The app exposes
> /health. This module is not adding a database, auth, or deployment.
> Dockerfile requirements: Use a multi-stage build. Use a Python 3.11
> slim base image. Install dependencies from requirements.txt. Copy only
> what the runtime needs. Create a non-root user named app. Switch to
> USER app before CMD. Expose port 8000. Do not bake secrets into the
> image. Do not use python:latest. Do not use uvicorn --reload in the
> container CMD. .dockerignore requirements: Exclude .env, .git, venv,
> .venv, __pycache__, .pytest_cache, node_modules if present, build
> artifacts, and local OS/editor files. Constraints: Show me the diff
> before applying. Do not modify application logic.

AI returned: a design summary plus a diff for both new files
(multi-stage `python:3.11-slim` build, non-root `app` user,
`.dockerignore` covering every listed category). After reviewing the
diff and replying "apply it," the AI wrote both files and — unprompted —
went on to actually build the image, run it, curl `/health`, `exec` into
the container to confirm the non-root user, and clean up afterward,
rather than stopping once the files were written.

**Prompt 2 — Security review**
> Review the Dockerfile and identify any line that could copy secrets,
> run as root, or make the image larger than necessary.

AI returned: no secrets-copying issue and no root-runtime issue (both
re-checked against the file rather than assumed from memory), but a real
"image larger than necessary" finding — `requirements.txt` bundles
`pytest`/`httpx` (test-only, confirmed via a grep across `backend/app/`
that found no imports of either) alongside the runtime dependencies, and
the Dockerfile's builder stage installs and copies all of it into the
final image. Flagged as a fix to consider; not applied at that point.

**Prompt 3 — Verification runbook**
> Help me verify the Docker artifacts for Module 4... Give me exact
> terminal commands to verify: 1. The image builds. 2. The container
> starts on port 8000. 3. GET /health responds from inside the running
> container mapping. 4. The container user is app, not root. 5.
> .dockerignore excludes .env, .git, virtual environments, and caches. 6.
> The Dockerfile does not copy secrets or use python:latest. Use these
> names unless there is a conflict: image: task-tracker:dev, container:
> tt-dev.

AI returned: a runnable checklist of commands per item, including an
empirical "canary file" test for item 5 instead of just grepping the
ignore file — placing a `.pyc` inside `app/__pycache__/`, a path that
*is* copied by the Dockerfile, and checking whether it survived into the
built image. This test is what later exposed the real `.dockerignore`
bug (see Prompt 4).

**Prompt 4 — Move to repo root + document**
> 1- Move the Dockerfile and .dockerignore file from backend/ to the main
> directory. Make all the required changes to both files regarding the
> pathes. 2- Update all the CLAUDE.md, README.md and all documentation
> files in docs/final/ to introduce the docker design.

AI returned: moved both files, updated the `COPY` sources to
`backend/requirements.txt`/`backend/app`, and — before touching any
documentation — actually ran the canary test designed in Prompt 3 for
real. It found that the original bare `.dockerignore` patterns
(`__pycache__/`, `venv/`, etc.) only matched at the build context's own
root, not nested paths like `backend/app/__pycache__/`, and rewrote every
pattern with a `**/` prefix. It then re-ran the full
build/run/health-check/non-root verification from the new root location
(confirming a 25.63 kB build-context transfer as evidence the ignore
file was actually working) before updating `CLAUDE.md`, `README.md`,
`mini-adr.md`, `verification.md`, `user-stories.md`, and this file.