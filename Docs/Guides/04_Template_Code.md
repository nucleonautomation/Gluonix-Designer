# Designer | Python | Writing a template class
A template class controls one frame. In the template editor choose **Templates** > **Manage** > **Edit class**. Keep the existing class name and its Template base. The runtime provides Template automatically.

## A button that reports a result

Use the starter design named My_Panel. Keep the child names Status and Action_1. Enter this class in Scripts/My_Panel.py.

```python
# Gluonix template class
class My_Panel(Template):
    Properties = {"Message":"Ready"}
    Events = ["On_Submit"]

    def On_Create(self):
        self._Count = 0
        self.Listen(self.Action_1,self.Submit)

    def Submit(self):
        self._Count += 1
        self.Status.Set(self.Message)
        self.Emit("On_Submit",self._Count)
```

Properties must be a literal dictionary of strings, numbers or switches. Events must be a literal list of names beginning with On_. Give methods, properties and child controls distinct names. Use a leading underscore for private methods and fields. The picker and code suggestions read class declarations without running them.

The runtime calls On_Create once per instance after constructing its children. Use self.Title for a child named Title, self.Root for the application and self._Frame for the frame itself. Listen connects a no-argument action to a control's On_Click by default. Supply another event as the third argument if needed. Emit sends the first value in Event.value and all arguments in Event.args. An optional On_Property(self, Key, Value) receives changes made through Config.

## Use a copy in an application

Insert My_Panel into Main. Open the main Python file and add the following code. Merge the body into On_Start if the project already has one.

```python
def On_Start(Root):
    Panel = Root.Main.My_Panel
    Panel.Config(Message="Submitted")
    Panel.Bind(On_Submit=lambda Event: Panel.Title.Set(str(Event.value)))
    Panel.Submit()
```

For this example add a Label named Title if your design does not have one. With a nested panel use its full parent path. For example, Root.Main.Body.My_Panel.Submit() addresses the instance under Body.

Keep reusable logic and imports inside the class script. An inserted design brings its class and the handlers attached to its children. Application startup code belongs to the host project. Review any references by string after renaming children, including calls to getattr. [Open the template library guide](04_Template_Library.md).
