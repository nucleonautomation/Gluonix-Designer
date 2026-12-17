# Designer | Build screens | Color, date and time pickers
Choose **Pickers** in Toolbox. Insert a field, then use the swatch or Pick button beside **Value** in Properties. Leave Value empty to show the placeholder. In a running app, click the field and choose **Apply** to confirm. **Cancel**, **Esc** and clicking outside discard the draft.

![A date picker opening near the right edge of a browser window](../Images/DatePicker.png)

| Field | Stored value | Try it |
| --- | --- | --- |
| [Color_Picker](../../Help/html/ui-color_picker.html) | #RRGGBB | Drag the hue strip and spectrum or type a hex value. |
| [Date_Picker](../../Help/html/ui-date_picker.html) | YYYY-MM-DD | Move a month with the single arrows and a year with the double arrows. |
| [Time_Picker](../../Help/html/ui-time_picker.html) | HH:MM | Use the quick minutes or the plus and minus buttons. |
| [Date_Time_Picker](../../Help/html/ui-date_time_picker.html) | YYYY-MM-DD HH:MM | Choose Next for time and Back for the calendar. |

All values use local time with minute precision. Set **Format_24** to False to show AM and PM. The stored hour stays in 24-hour format. **Clear** returns an empty string. A confirmed change fires On_Change with Event.value. Calling Set or Clear in code is silent.

## Place the popup

Open without coordinates to follow the field. The panel tries below first, then above, and fits within the available area. When the field moves it follows. For a specific location, Left and Top use desktop screen coordinates in Native and viewport pixels in Web app. Zero is a valid coordinate. A new picker closes the previous one in the same window.

```python
def Choose_Date(Root, Widget, Event):
    Root.Main.Date_Picker_1.Open(Left=40, Top=80)
```

## Use a popup from Python

For a button or entry, use GUI.Pick directly. The callback runs on Apply or Clear. It receives an empty string on Clear. The returned popup has a Close method.

```python
def Choose_Color(Root, Widget, Event):
    def Apply_Color(Choice):
        Widget.Config(Background=Choice.value or "#5146DE")
    Root.Root.Pick("Color_Picker", Target=Widget, Function=Apply_Color, Value="#5146DE")
```

For a working example, try [Event_Card](03_Templates.md).
