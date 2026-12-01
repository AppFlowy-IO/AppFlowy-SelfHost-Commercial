# Create and link a release checklist dashboard

Build a dashboard in **Release checklist**, then link it in **Weekly release update** so the team can follow the same tasks in both documents.

In AppFlowy Web on a desktop browser, open your task grid. To follow the example from scratch, click **+** beside a space, choose **Grid**, and name the database **Release tasks**. Enter the three tasks shown below in **Name** and check **Done** for the release notes.

![Release tasks grid with Review release notes checked and Run the smoke test and Publish the release still open](assets/dashboards/release-tasks.png)

## Create a dashboard

1. Open a document you can edit, such as **Release checklist**. Click an empty paragraph, type `/dashboard`, and choose **Dashboard**.

   ![The slash menu in Release checklist shows Dashboard and Linked Dashboard](assets/dashboards/dashboard-slash-menu.png)

2. In the window that opens, click the **Dashboard** title, type **Release readiness**, and press **Enter**. This is the name you’ll search for later.
3. Click **New view**, then **Other data sources**. Search for **Release tasks** and select its grid view to add it as a widget. The view is called **Task list** here, or **Grid** if you kept the default name.

   ![The New view picker shows the Task list grid under Release tasks](assets/dashboards/task-view-picker.png)

4. Click **Done** in the dashboard toolbar, then press **Esc**. The checklist now appears inside the document.

## Link an existing dashboard

1. Open a second document, such as **Weekly release update**. Click an empty paragraph, type `/linked dashboard`, and choose **Linked Dashboard**.
2. In **Link to an existing database**, search for **Release readiness**. Click the indented **Release readiness** dashboard to copy its widgets and layout. Clicking the **New Database** row above it starts an empty dashboard.

   ![The picker shows New Database with the Release readiness dashboard indented beneath it](assets/dashboards/linked-dashboard-picker.png)

3. To give the linked dashboard its own title, click **View of New Database**, type **Weekly checklist**, and press **Enter**.

Check **Done** beside **Run the smoke test** in the weekly update. Open **Release checklist** and you’ll see the same task checked there. Both dashboards use the same task rows, and you can arrange their widgets independently.

![Weekly release update shows the linked Task list with the release notes and smoke test checked and the release still open](assets/dashboards/weekly-release-update.png)
