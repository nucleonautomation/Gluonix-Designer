# Designer | Get started | Built-in template catalog
Choose **Templates** under the toolbox search field and type any name below. All 50 designs have Studio, Compact and Touch layouts. Use [the library guide](04_Template_Library.md) for insertion and [Writing a template class](04_Template_Code.md) for customization.

## Feedback

| Template | How to use it |
| --- | --- |
| Loading_Panel | Call Start("Loading orders") when work begins and Stop() when it finishes. Handle On_Cancel to cancel your own task. |
| Progress_Panel | Call Set_Progress(40) for 40 percent. The remaining time is estimated from elapsed time. |
| Splash_Screen | Use Stage("Reading preferences", 1, 3). The final stage completes the operation. |
| Task_Manager | Call Set_Task(0, 75) for the first of three progress bars. Cancel resets all three. |
| Loading_Overlay | Place last in a parent to cover its contents during work. Call Start() and Stop(). |

## Accounts

These controls collect and validate fields. Connect the event to your own identity service. Do not log credentials or interpret a submitted form as a successful login.

| Template | Event and purpose |
| --- | --- |
| Login_Form | On_Login delivers email and password. |
| Registration_Form | On_Register checks name, email and matching passwords. |
| Password_Change | On_Change_Password sends current and new credentials for verification. |
| PIN_Access | On_Unlock supplies a numeric PIN of the configured length. |
| User_Profile | On_Save supplies the user's contact fields. |

## Dialogs

| Template | How to use it |
| --- | --- |
| Message_Box | Call Open("Saved") and handle On_Accept. |
| Confirmation | Connect On_Accept and On_Cancel to your decision. |
| Notification_Center | Notify("Saved") returns a key for Dismiss. Timeout is in milliseconds. |
| Input_Dialog | Read the submitted string from Event.value in On_Accept. |
| Error_Report | Use Open("Could not save", Details) with sanitized diagnostics. Select and copy the details if needed. |

## Navigation

| Template | How to use it |
| --- | --- |
| Application_Shell | Add child panels named Overview, Projects and Settings under Content. Navigate(1) shows Projects. |
| Navigation_Sidebar | Connect On_Navigate to your own screen switching function. |
| Navigation_Header | Use horizontal actions above an existing view. |
| Multi_Step_Wizard | Put Account, Details and Review panels in Content. Handle On_Finish. |
| List_Details | Choose an item in the list and render its details in Content. |

## Data

| Template | How to use it |
| --- | --- |
| Data_Browser | Load a list of dictionaries. Filter, choose a field by name, sort and page through results. |
| Record_Manager | Use Set_Records with a dictionary. On_Change_Records returns a copy for your own storage. |
| CSV_Manager | Open UTF-8 CSV, check column counts and save a copy. |
| JSON_Editor | Load text or a Python data structure. Validate parses and formats JSON. |
| Filter_Panel | Load records and use On_Filter to update another control with matching rows. |

## Dashboard

| Template | How to use it |
| --- | --- |
| Metric_Card | Set Unit and Target, then call Update_Value. |
| Live_Chart | Send numeric samples to Add_Sample or try simulated values. |
| Dashboard_Grid | Set_Metrics accepts a dictionary of up to four figures. |
| Statistics_Panel | Set_Data calculates count, average, low and high. |
| Activity_Timeline | Add_Line appends a timestamped activity with the newest item first. |

## Files

| Template | How to use it |
| --- | --- |
| File_Selector | Handle On_Files for a list of selected paths. |
| File_Queue | Browse for multiple files and step through the queue. |
| Image_Viewer | Browse for a supported image or call Load with a list containing its path. |
| Image_Gallery | Select multiple images. Advance steps to the next image. |
| Media_Controller | Connect On_Play and On_Seek to your playback engine. Duration is in seconds. |

In a browser the file chooser uploads selected files to the running app. Use server-side paths for Load. The media controller supplies transport controls. See Video Player in [Python examples](03_Templates.md) for video decoding.

## Settings

| Template | How to use it |
| --- | --- |
| Settings_Panel | Apply and revert settings in memory. Handle On_Apply to persist values. |
| Theme_Settings | Select Auto, Light or Dark for the running app. |
| Connection_Settings | Validate host and port before passing them to your own connection code. |
| Preferences_Editor | Load named preferences and edit them before applying. |
| About_Panel | Configure Product, Release and Author. Use On_More for a link or help. |

## Industrial

These panels display values and emit events. Connect them to your own data sources. They do not operate hardware.

| Template | How to use it |
| --- | --- |
| Sensor_Card | Update_Value shows the latest reading and emits On_Limit at the threshold. |
| Alarm_Manager | Add_Line records a message. On_Acknowledge receives the current list before clearing. |
| Equipment_Status | Set_State accepts Running, Idle or Fault. |
| Trend_Viewer | Set Window_Size and send readings to Add_Sample. |
| Production_Counter | Increment adds one unit. Reset clears the count. |

## Developer

| Template | How to use it |
| --- | --- |
| Log_Viewer | Use Add_Line(Message, Level) and filter recent entries. |
| System_Monitor | Sample reports platform, process ID, thread count and process CPU time on the host. |
| Process_Viewer | Sample lists the current Python process and active multiprocessing children. |
| Code_Editor_Panel | Check Python syntax without running the text. Save a copy to keep edits. |
| Data_Inspector | Load structured values to inspect their JSON representation and type. |
