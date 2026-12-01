# Create and link a dashboard

A dashboard brings database views together on one page. Here, a team adds its **Task list** grid to a dashboard so it can review the same release checklist in its meeting notes.

https://github.com/user-attachments/assets/05c648b6-3999-44fd-9886-9ba198cee7d3

[Download the 38-second walkthrough with narration and captions (MP4)](assets/dashboards/dashboard-walkthrough.mp4?raw=true)

## Create a dashboard in a database

1. Open a database you can edit, such as **Release tasks**. Click **+** beside the view tabs and choose **Dashboard**.
2. Right-click the new **Dashboard** tab and choose **Rename**. Enter **Release overview** and click **Save**.
3. Click **New view** to add a widget. Under **Views on Release tasks**, choose the **Task list** grid, then click **Done**.

![The plus menu beside the Task list tab, with Dashboard highlighted](assets/dashboards/add-dashboard-view.png)

You can also start a new dashboard directly in a document. Type `/dashboard` on a blank line and choose **Dashboard**.

## Link the dashboard in a document

1. Open your meeting notes. On a blank line, type `/linked dashboard` and choose **Linked Dashboard**.
2. Search for **Release overview**. Click the indented **Release overview** dashboard under **Release tasks**.

![In the meeting notes, the picker shows Release overview beneath the Release tasks database](assets/dashboards/choose-existing-dashboard.png)

The checklist now appears in your notes. Checking off a task here also updates it in **Release tasks**.
