from . import X_Platform

__all__ = [
    "Terminal", "Workspace", "Document_Tabs", "Dock_Manager",
    "Keyboard", "Number_Pad",
    "Number", "Masked_Entry", "Tags", "Combo_Box",
    "Toolbar", "Status_Bar", "Breadcrumb", "LED",
    "Property_Grid", "Font_Picker",
    "Color_Picker", "Date_Picker", "Time_Picker", "Date_Time_Picker",
    "Splitter", "Dock", "Tabs", "Accordion", "Command_Palette",
    "GUI", "Popup", "Frame", "Label", "Button", "Entry", "Explorer", "Image", "Dynamic", "Editor", "Switch",
    "Check", "Radio", "Variable", "Bar", "Circular", "Network", "Scale", "Knob", "Select", "List", "Log",
    "Text", "Code", "Tree", "Table", "Line", "Menu", "Chart", "Scene", "Flowchart", "Compound",
]

LAZY_MAP = {
    "Terminal": ".X_Terminal",
    "Workspace": ".X_Desktop", "Document_Tabs": ".X_Desktop", "Dock_Manager": ".X_Desktop",
    "Keyboard": ".X_Keyboard",
    "Number_Pad": ".X_Keyboard",
    "Number": ".X_Fields",
    "Masked_Entry": ".X_Fields",
    "Tags": ".X_Fields",
    "Combo_Box": ".X_Fields",
    "Toolbar": ".X_Bars",
    "Status_Bar": ".X_Bars",
    "Breadcrumb": ".X_Bars",
    "LED": ".X_Bars",
    "Property_Grid": ".X_Properties",
    "Font_Picker": ".X_Properties",
    "Color_Picker": ".X_Pickers",
    "Date_Picker": ".X_Pickers",
    "Time_Picker": ".X_Pickers",
    "Date_Time_Picker": ".X_Pickers",
    "Splitter": ".X_Splitter",
    "Dock": ".X_Splitter",
    "Tabs": ".X_Tabs",
    "Accordion": ".X_Tabs",
    "Command_Palette": ".X_Command_Palette",
    "GUI":      ".X_GUI",
    "Popup":    ".X_Popup",
    "Frame":    ".X_Frame",
    "Label":    ".X_Label",
    "Button":   ".X_Button",
    "Entry":    ".X_Entry",
    "Image":    ".X_Image",
    "Dynamic":  ".X_Dynamic",
    "Editor":   ".X_Editor",
    "Explorer": ".X_Explorer",
    "Switch":   ".X_Switch",
    "Check":    ".X_Check",
    "Radio":    ".X_Radio",
    "Variable": ".X_Radio",
    "Bar":      ".X_Bar",
    "Circular": ".X_Circular",
    "Network":  ".X_Network",
    "Scale":    ".X_Scale",
    "Knob":     ".X_Knob",
    "Select":   ".X_Select",
    "List":     ".X_List",
    "Text":     ".X_Text",
    "Code":     ".X_Code",
    "Tree":     ".X_Tree",
    "Table":    ".X_Table",
    "Log":      ".X_Log",
    "Line":     ".X_Line",
    "Menu":     ".X_Menu",
    "Chart":    ".X_Chart",
    "Scene":    ".X_Scene",
    "Flowchart":".X_Flowchart",
    "Compound": ".X_Compound",
}


def __getattr__(Name):
    if Name not in LAZY_MAP:
        raise AttributeError(Name)
    return X_Platform.widget(Name, LAZY_MAP[Name])


def __dir__():
    return sorted(set(globals()) | set(__all__))
