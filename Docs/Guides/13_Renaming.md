# Runtime | Names and compatibility | Renaming safely
Select a widget in Explorer, edit **Name** under Properties and choose **Apply changes**. To change a caption without affecting code, edit **Value** or **Text** instead.

## Name rules

Names are case-sensitive Python identifiers. Each name must be unique among children of the same parent. All screens are siblings under Root. A frame called Billing and a frame called Shipping can each have an Email entry. Avoid leading underscores, Python keywords and reserved runtime members such as Parent, Children, Path, Root and Show.

## What a rename changes

Renaming `Email` to `Address` in Billing leaves Shipping unchanged.

| Before | After |
| --- | --- |
| `Root.Main.Billing.Email.Get()` | `Root.Main.Billing.Address.Get()` |
| `Root.Main.Shipping.Email.Get()` | `Root.Main.Shipping.Email.Get()` |

Renaming a frame updates paths through that frame. Renaming a screen also updates literal `Root.Show("Main")` calls, page lookups and simple comparisons with `Root.Active`. Earlier flat references such as `App.Count` and `App.Widgets["Count"]` are updated when the name identifies the control.

Designer checks all Python files before applying the change. Fix any syntax error reported in Output. Event mappings stay connected to the same functions. A handler may still have its original function name, which is useful when copies share it. Use toolbar **Undo** to revert the change.

## Review relative and dynamic code

Check relative references such as `Widget.Parent.Status`, local aliases, strings built at runtime, dictionary keys and code outside the project. One shared function may serve several different frames. Renaming a sibling on one copy can break that function for that copy. Test each affected panel.

Calling `Widget.Config(Name="New_Name")` changes the live widget's name for this run. Its parent and descendants reflect the new path. Use Properties to change the saved design and update Python references.
