# Python UI | Callbacks | Input, events and timers
Bind a named event to a callable. In direct UI, pass a function to Bind. In Designer, choose an event in the Events panel and use a two-argument handler.

## Handle input

```python
def _Wire(Field, Label):
    def _Update(Event=None):
        Label.Set(Field.Get().strip() or 'No value')
    Field.Bind(On_Change=_Update)
    _Update()
```

Entry reports text changes. Pointer events can expose x and y on the receiving control, x_root and y_root for the screen, and event for the underlying toolkit event. A specialized change notification might supply value instead. Check the available fields before using them.

## Common event keywords

| Activity | Bind keywords |
| --- | --- |
| Pointer | On_Click, On_Press, On_Release, On_Double_Click, On_Motion |
| Drag | On_Drag, On_Right_Drag, On_Middle_Drag |
| Secondary button | On_Right_Click, On_Right_Release, On_Right_Double_Click |
| Hover | On_Hover_In, On_Hover_Out |
| Keyboard | On_Key, On_Key_Release |
| Focus | On_Focus_In, On_Focus_Out |
| Layout | On_Configure, On_Map, On_Unmap |
| Control state | On_Change, On_Show, On_Hide, On_Animate |

A control may specialize its own Bind method. For example, a Button dispatches its Click handler from its press implementation. Modifiers on pointer actions can use names such as On_Control_Click. Test the event on your chosen widget.

## Schedule a callback

```python
def _Schedule(Root, Label, Cancel_Button):
    Token = Root.After(1500, lambda: Label.Set('Done'))
    Cancel_Button.Bind(On_Click=lambda Event: Root.After_Cancel(Token))
```

After uses milliseconds and returns a handle. Pass a function, not the result of calling it. To avoid scheduling repeated work, cancel a pending callback when a control is removed.
