"""Portable defaults and validation shared by Designer and the UI."""

from decimal import Decimal, InvalidOperation

Sizes = {"Number":(174,40),"Combo_Box":(220,40),"Masked_Entry":(210,40),"Font_Picker":(244,40),
         "Tags":(320,112),"Property_Grid":(350,282),"Toolbar":(400,48),"Status_Bar":(420,34),
         "Breadcrumb":(380,40),"LED":(130,38),"Keyboard":(500,236),"Number_Pad":(246,224)}
Defaults = {
    "Number":dict(Value=0,Minimum=0,Maximum=100,Increment=1,Precision=0,Keyboard="Off"),
    "Combo_Box":dict(Keyboard="Off",Choices="Apple, Apricot, Banana, Mango",Value="",Placeholder="Search or type"),
    "Masked_Entry":dict(Mask="###-###-####",Value="",Placeholder="",Keyboard="Off"),
    "Font_Picker":dict(Choices="Segoe UI, Arial, Georgia, Trebuchet MS, Courier New, Times New Roman, Consolas",
                       Font_Family="Segoe UI",Font_Size=14,Font_Weight="normal"),
    "Tags":dict(Value="",Keyboard="Off",Placeholder="Add a tag"),
    "Property_Grid":dict(Keyboard="Off",Choices="General.Name=Project, General.Visible=True, Layout.Width=320, Layout.Height=180"),
    "Toolbar":dict(Choices="+ New, Open, |, Save"),
    "Status_Bar":dict(Choices="Ready, Line 1, 100%"),
    "Breadcrumb":dict(Value="Home / Projects / Design"),
    "LED":dict(Value="Ready",Choices="Ready=#139A69, Busy=#EA990D, Error=#D54152, Off=#8993A5"),
    "Keyboard":{}, "Number_Pad":{}
}

def Items(Value):
    Values = Value.split(",") if isinstance(Value,str) else Value
    return [str(Item).strip() for Item in Values if str(Item).strip()]

def Require_Number(Value, Options):
    try:
        Number, Low, High, Step = (Decimal(str(Item)) for Item in (Value,Options["Minimum"],Options["Maximum"],Options["Increment"]))
        Precision = Options["Precision"]
        if type(Precision)!=int or not 0<=Precision<=10:
            raise ValueError("Precision must be a whole number from 0 to 10.")
        Unit = Decimal(1).scaleb(-Precision)
        if not all(Item.is_finite() and abs(Item)<10**15 for Item in (Number,Low,High,Step)):
            raise ValueError("Use finite numbers below 15 digits.")
        if Low>High or Step<=0 or any(Item.quantize(Unit)!=Item for Item in (Low,High,Step)):
            raise ValueError("Check limits, positive increment and decimal precision.")
        Result = min(High,max(Low,Number.quantize(Unit)))
        return float(Result) if Precision else int(Result)
    except InvalidOperation as Error:
        raise ValueError("Enter a valid number.") from Error

def Format_Mask(Pattern, Text):
    Tests = {"#":str.isdecimal,"A":str.isalpha,"*":str.isalnum}
    if not Pattern or not any(Char in Tests for Char in Pattern):
        raise ValueError("Include #, A or * in the mask.")
    Output, Pending, Index = "", "", 0
    for Char in str(Text):
        while Index<len(Pattern) and Pattern[Index] not in Tests:
            Pending += Pattern[Index]
            Index += 1
        if Index>=len(Pattern):
            break
        if Tests[Pattern[Index]](Char):
            Output += Pending+Char
            Pending = ""
            Index += 1
    Remaining = Pattern[Index:]
    if not any(Char in Tests for Char in Remaining):
        return Output+Pending+Remaining
    return Output

def Require_States(Choices):
    import re
    States = {}
    for Row in Items(Choices):
        Name, Separator, Color = Row.partition("=")
        if not Name.strip() or not re.fullmatch("#[0-9A-Fa-f]{6}", Color.strip()):
            raise ValueError("Use states such as Ready=#139A69, Error=#D54152.")
        States[Name.strip()] = Color.strip()
    return States

def Require_Control(Kind, Values):
    Options = {**Defaults.get(Kind,{}),**Values}
    if Kind in ("Number","Masked_Entry","Entry","Code","Text","Combo_Box","Tags","Property_Grid") and Options.get("Keyboard","Off") not in ("Off","Full","Numeric"):
        raise ValueError("Choose Off, Full or Numeric for Keyboard.")
    if Kind=="Number":
        Require_Number(Options["Value"],Options)
    elif Kind=="Masked_Entry":
        Format_Mask(Options["Mask"],Options["Value"])
    elif Kind=="LED":
        if Options["Value"] not in Require_States(Options["Choices"]):
            raise ValueError("Value must match an LED state.")
    elif Kind=="Font_Picker":
        if Options["Font_Weight"] not in ("normal","bold") or not 1<=int(Options["Font_Size"])<=200 or not str(Options["Font_Family"]).strip():
            raise ValueError("Choose a font family and size from 1 to 200.")
    elif Kind=="Property_Grid":
        Rows = Items(Options["Choices"])
        Keys = [Row.partition("=")[0].strip() for Row in Rows]
        if any("=" not in Row for Row in Rows) or len(set(Keys))!=len(Keys) or "" in Keys:
            raise ValueError("Use unique properties such as Layout.Width=320.")
    return Options
