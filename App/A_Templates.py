"""Template palette, version review and project-tab editing."""
import difflib
from pathlib import Path
from copy import deepcopy
from App.A_Panel import Panel, Ink, Muted, Pale, Tint, Violet, White, Stroke
from Lib.L_Patterns import Build, Catalog, Groups, Variants
from Lib.L_Project import Read_Project, Require_Identifier, Project_Sources, Set_Pane, History
from Lib.L_Template import Contract
from Lib.L_Template_Library import Place, Install, Capture, Export_Package, Require_Panel

def _Miniature(View, Document, X, Y, Width, Height):
    Page = Document["screens"][0]
    Frame = Page["nodes"][0]
    W,H = Frame["props"]["Width"],Frame["props"]["Height"]
    Ratio = min((Width-14)/W,(Height-12)/H)
    A,B = X+int((Width-W*Ratio)/2),Y+int((Height-H*Ratio)/2)
    View.Draw_Box(X,Y,Width,Height,Pale,6)
    View.Draw_Box(A,B,int(W*Ratio),int(H*Ratio),White,4,Stroke)
    for Item in Page["nodes"][1:]:
        if Item["parent_id"]!=Frame["id"]:
            continue
        Props = Item["props"]
        Left,Top,Wide,High = [int(Props[Key]*Ratio) for Key in ("Left","Top","Width","Height")]
        if Left<0 or Top<0 or Left+Wide>W*Ratio+1 or Top+High>H*Ratio+1:
            continue
        if Item["kind"]=="Label":
            if Ratio>.44:
                View.Text(A+Left+Wide//2,B+Top+High//2,Props.get("Value",""),Ink,10,Anchor="mm",Limit=Wide)
            else:
                View.Draw_Box(A+Left+Wide//4,B+Top+High//2,max(1,Wide//2),2,Muted,1)
        elif Wide>1 and High>1:
            Primary = Item["kind"]=="Button" and Props.get("Background")!="#E5E9F6"
            View.Draw_Box(A+Left,B+Top,Wide,High,Violet if Primary else Tint,3,Stroke)
            if Item["kind"] in ("Button","Entry") and High>=14:
                Text = Props.get("Placeholder") if Item["kind"]=="Entry" else Props.get("Value")
                View.Text(A+Left+Wide//2,B+Top+High//2,Text or "",White if Primary else Muted,10,Anchor="mm",Limit=Wide-4)

class Templates_Mixin:
    @property
    def _Template_Folder(self):
        return self._Folder/"Template_Library"

    def _Template_Files(self):
        return {Item["template"]["file"] for Page in self._Document["screens"] for Item in Page["nodes"] if "template" in Item}

    def _Template_Commands(self):
        return [("Template library","Browse, preview and insert",self._Browse_Templates),
                ("Manage templates","Create • edit • import • export",self._Template_Menu),
                ("Save frame as template","Include nested widgets and handlers",self._Capture_Template),
                ("Import template","Review Python before running",self._Import_Template)]

    def _Read_Library(self):
        self._Installed = {}
        for File in sorted(self._Template_Folder.glob("*/Main.py")):
            try:
                Document = Read_Project(File)
                Frame = Require_Panel(Document)
                self._Installed["@"+File.parent.name] = (Document,File,Frame["template"])
            except Exception as Error:
                self._Log(f"Skipped {File.parent.name} — {Error}")

    def _Toggle_Templates(self):
        if self._Template_Mode:
            self._Template_Mode = False
            self._Search.Config(Placeholder="Search widgets")
            self._Search.Set("")
            self._Tool_Scroll = 0
            self._Palette.Redraw()
        else:
            self._Browse_Templates()

    def _Browse_Templates(self, Group="All"):
        self._Read_Library()
        self._Template_Mode = True
        self._Template_Filter = Group
        self._Search.Config(Placeholder="Search templates")
        self._Search.Set("")
        self._Tool_Scroll = 0
        self._Palette.Redraw()

    def _Template_Source(self, Key):
        if Key in self._Installed:
            Document,File,Info = self._Installed[Key]
            return Read_Project(File),File
        return Build(Key,self._Template_Variant),None

    def _Template_Group_Menu(self):
        Rows = [(Group,"Show in toolbox",lambda Key=Group:self._Browse_Templates(Key))
            for Group in ("All","My library","Favorites","Recent",*Groups)]
        self._Menu("Template collections",Rows,"","Cards")

    def _Template_Header(self, View):
        Width = View._Canvas_Width
        View.Button(7,7,Width-104,25,"Widgets",self._Toggle_Templates,Pale,Violet,True,Size=11)
        View.Button(9,79,Width-18,30,"Templates  ▾",self._Template_Menu,Violet,White,True,Icon="Frame")
        View.Button(9,114,Width-18,26,self._Template_Filter+"  ▾",self._Template_Group_Menu,Tint,Ink,Size=12)

    def _Draw_Templates(self, View):
        Term = self._Search.Get().lower().strip().replace(" ","_")
        Group = self._Template_Filter
        Keys = [*self._Installed,*Catalog]
        Favorites = self._Preferences.get("template_favorites",[])
        if Group in ("Favorites","Recent"):
            Keys = [Key for Key in (Favorites if Group=="Favorites" else self._Preferences.get("template_recent",[])) if Key in Keys]
        Rows = []
        for Key in Keys:
            Info = self._Installed[Key][2] if Key in self._Installed else {}
            Category = Info.get("category",Catalog.get(Key))
            if Group=="My library" and not Info or Group in Groups and Category!=Group:
                continue
            if Term not in (Key+" "+str(Category)+" "+Info.get("description","")).lower().replace(" ","_"):
                continue
            Rows.append((Key,Category,Info))
        Width = View.Measure(len(Rows)*53)
        for Y,(Key,Category,Info) in View.Visible(Rows,53):
            Action = lambda Mode,Event,Item=Key:self._Palette_Drag(Mode,Event,(Item,False))
            Hover = View.Action(8,Y,Width-16,49,None,Action)
            View.Draw_Box(8,Y,Width-16,49,Tint if Hover else White,6,Stroke)
            Title = Key.lstrip("@").replace("_"," ")
            View.Text(17,Y+15,Title,Ink,12,True,Limit=Width-35)
            if Key in Favorites:
                View.Icon(Width-32,Y+24,"Pin")
            View.Text(17,Y+34,Category+"  ·  "+Info.get("variant",self._Template_Variant),Muted,10,Limit=Width-35)
        if not Rows:
            View.Text(14,20,"No matches",Muted)

    def _Template_Menu(self):
        self._Read_Library()
        Rows = []
        if self._Document.get("options",{}).get("template_editor"):
            Rows += [("Edit information","Author, version, category and license",self._Template_Info),
                     ("Edit class","Properties, events and methods",lambda:self._Jump(self._Panel_Frame()["template"]["file"])),
                     ("Test template","Run or stop in the selected target",self._Run),
                     ("Save template","Store in My library",self._Save),
                     ("Export template","Share a .gxt source package",self._Export_Template)]
        if self._Node.get("template"):
            Rows.append(("Open selected class",self._Node["template"]["file"],lambda:self._Jump(self._Node["template"]["file"])))
        Rows.extend([("New template","Start a visual design with a Python class",self._New_Template),
                     ("Save frame as template","Use the selected frame and its children",self._Capture_Template),
                     ("My library","Installed versions and local designs",lambda:self._Browse_Templates("My library")),
                     ("Import template","Choose a .gxt package or Main.py",self._Import_Template),
                     ("Change layout",self._Template_Variant+"   •   Built-in variants",self._Variant_Menu),
                     ("Collections","Categories, recent and favorites",self._Template_Group_Menu)])
        Tools = Rows
        Keys = [*self._Installed,*Catalog]
        Items = [(Key.lstrip("@").replace("_"," "),self._Installed[Key][2]["category"] if Key in self._Installed else Catalog[Key],
                  lambda Item=Key:self._Template_Detail(Item)) for Key in Keys]
        Cache = {}
        def _Preview(View, Index, Name, Detail, X, Y, Width, Height):
            Key = Keys[Index]
            if Key not in Cache:
                Cache[Key] = self._Installed[Key][0] if Key in self._Installed else Build(Key,self._Template_Variant)
            _Miniature(View,Cache[Key],X,Y,Width,Height)
        self._Menu("Templates",Items,"","Gallery",_Preview,[("Library",Items),("Manage",Tools)])

    def _Variant_Menu(self, Key=None):
        def _Select(Variant):
            self._Template_Variant = Variant
            self._Palette.Redraw()
            if Key:
                self._Template_Detail(Key)
        self._Menu("Choose a built-in layout",[(Variant,f"{Size} px wide",lambda Name=Variant:_Select(Name))
            for Variant,Size in zip(Variants,(432,354,504))],"Current layout   ·   "+self._Template_Variant,"Gallery")

    def _Favorite(self, Key):
        Items = self._Preferences.setdefault("template_favorites",[])
        Items.remove(Key) if Key in Items else Items.append(Key)
        self._Remember_Workspace()
        self._Palette.Redraw()
        self._Template_Detail(Key)


    def _Template_Detail(self, Key):
        self._Close_Dialog()
        Document,File = self._Template_Source(Key)
        Frame = Require_Panel(Document)
        Info = Frame["template"]
        Values,Events,Methods = Contract(Document,Frame,True)
        Favorite = Key in self._Preferences.get("template_favorites",[])
        Matching = self._Node.get("template",{}).get("class")==Info["class"]
        Width,Height = min(self._Width-24,832),min(self._Height-24,492)
        def _Run(Action):
            self._Close_Dialog()
            self._Guard(Action)
        def _Draw(View):
            View.Draw_Box(0,0,Width,Height,White,9,Stroke)
            View.Text(22,30,Document["title"],Ink,20,True,Limit=Width-250)
            View.Button(Width-212,14,120,32,"Pinned" if Favorite else "Favorite",lambda:self._Favorite(Key),Tint,Violet,True,Icon="Pin")
            View.Button(Width-84,14,65,32,"Close",self._Close_Dialog,Pale)
            View.Text(22,60,Info["category"]+"   /   "+Info["variant"]+"    •    v"+Info["version"]+"    •    "+(Info["author"] or "Local"),Muted,12,Limit=Width-44)
            _Miniature(View,Document,22,87,Width//2-34,Height-210)
            X = Width//2+9
            Rows = [("PROPERTIES",Values),("EVENTS",Events),("METHODS",Methods)]
            for Index,(Label,Items) in enumerate(Rows):
                Y = 103+Index*62
                View.Text(X,Y,Label,Violet,11,True)
                View.Text(X,Y+23,", ".join(Items) or "—",Ink,12,Limit=Width-X-24)
            View.Text(X,290,"Requirements   "+(Info.get("dependencies") or "Gluonix"),Muted,12,Limit=Width-X-24)
            View.Text(X,314,"License   "+(Info.get("license") or "See source"),Muted,12,Limit=Width-X-24)
            View.Text(22,Height-100,Info["description"],Ink,13,Limit=Width-44)
            View.Text(22,Height-76,"Imported Python runs on this computer. Review before Run." if Info.get("imported") else
                "Copy for independent edits. Linked copies share their layout and class in this project.",Muted,12,Limit=Width-44)
            Buttons = [("Insert copy",lambda:self._Insert((Key,False,"insert"))),("Link",lambda:self._Insert((Key,True,"insert"))),
                ("Edit" if File else "Customize",lambda:self._Edit_Template(Document,File)),("Review",lambda:self._Review_Template(Document))]
            if Matching:
                Buttons.append(("Update",lambda:self._Confirm_Update(Key)))
            elif File:
                Buttons.append(("Export",lambda:self._Write_Package(Document,File.parent)))
            else:
                Buttons.append(("Layout",lambda:self._Variant_Menu(Key)))
            Span = (Width-36)//len(Buttons)
            for Index,(Label,Action) in enumerate(Buttons):
                View.Button(21+Span*Index,Height-52,Span-7,33,Label,lambda Call=Action:_Run(Call),
                    Violet if not Index else Pale,White if not Index else Ink,True,Size=12)
        self._Dialog = Panel(self._Host,(self._Width-Width)//2,(self._Height-Height)//2,Width,Height,_Draw)

    def _Drop_Template(self, Choice, Parent, Pane, Width, Height, X, Y):
        Key,Linked = Choice[:2]
        if X is None and len(Choice)==2:
            return self._Template_Detail(Key)
        if not self._Apply():
            return
        Document,File = self._Template_Source(Key)
        Replace = self._Node if len(Choice)>2 and Choice[2]=="replace" else None
        Resources = self._Path.parent if self._Path else self._Folder
        Before = deepcopy(self._Document)
        Result,Frame,Warning = Place(Document,File.parent if File else Resources,self._Document,
            self._Screen_Index,Resources,Parent,Linked,Replace)
        Props = Frame["props"]
        if not Replace:
            Owner = next((Node for Node in Result["screens"][self._Screen_Index]["nodes"] if Node["id"]==Parent),None)
            Set_Pane(Frame,Owner,Pane)
            Left = ((Width//2 if X is None else X)-Props["Width"]//2)
            Top = ((Height//2 if Y is None else Y)-Props["Height"]//2)
            Props.update(Left=max(0,min(Left,Width-Props["Width"])),Top=max(0,min(Top,Height-Props["Height"])))
        if self._Coding:
            self._Switch(self._Screen_Index)
        self._History._Document = Result
        self._Selected = [Frame["id"]]
        if Result.get("options",{}).get("imported_templates"):
            self._Trusted.discard(self._Recovery)
        self._Finish(Before)
        Recent = self._Preferences.get("template_recent",[])
        self._Preferences["template_recent"] = [Key]+[Item for Item in Recent if Item!=Key][:14]
        self._Remember_Workspace()
        self._Log(Warning or ("Inserted "+Frame["name"]+"    •    "+Frame["template"]["file"]))
        if not Replace and (Props["Width"]>Width or Props["Height"]>Height):
            self._Log("The template exceeds its parent. Enlarge the parent or choose Compact.")

    def _Edit_Template(self, Document, File=None):
        self._Add_Project(Document,File)
        if self._Document is not Document:
            return
        self._Browse_Templates()
        self._Selected = [Document["screens"][0]["nodes"][0]["id"]]
        self._Refresh()
        self._Log("Template editor    •    Templates menu for class, details, test and export.")

    def _New_Template(self):
        def _Create(Name):
            Name = Require_Identifier(Name.strip())
            if Name in Catalog:
                raise ValueError("Choose a new name or customize the built-in template.")
            self._Edit_Template(Build(Name,self._Template_Variant))
        self._Ask("New template","My_Panel",_Create,"Choose a Python class name.","Create")

    def _Capture_Template(self):
        if self._Node.get("kind")!="Frame":
            raise ValueError("Select a frame and its children will be included.")
        def _Save(Name):
            if not self._Apply():
                return
            Folder = self._Path.parent if self._Path else self._Folder
            Document,Warning = Capture(self._Document,self._Screen_Index,self._Node,Folder,Require_Identifier(Name.strip()))
            if Folder!=self._Folder:
                self._Import_Export(Document,self._Path)
            self._Edit_Template(Document)
            if Warning:
                self._Log(Warning)
        self._Ask("Save frame as template",self._Node["name"],_Save,"Review any external references in copied handlers.","Edit template")

    def _Panel_Frame(self):
        return Require_Panel(self._Document)

    def _Template_Info(self):
        Info = self._Panel_Frame()["template"]
        import re
        from App.A_Forms import Settings
        def _Save(Draft):
            if not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){2}",Draft["version"]):
                raise ValueError("Use a template version such as 1.0.0.")
            Before = deepcopy(self._Document)
            Info.update({Key:Value.strip() for Key,Value in Draft.items()})
            self._Finish(Before)
        Rows = [(Key,Key.title(),Info.get(Key,""),"Add "+Key)
                for Key in ("description","category","author","version","license","dependencies")]
        Settings(self,"Template information","Edit this template. Use Save as to keep a separate version.",Rows,_Save)

    def _Import_Template(self):
        File = self._Root.File()
        if File:
            Target = Install(Path(File),self._Template_Folder)
            self._Browse_Templates("My library")
            self._Template_Detail("@"+Target.parent.name)

    def _Export_Template(self):
        if self._Apply():
            self._Write_Package(self._Document,self._Path.parent if self._Path else self._Folder)

    def _Write_Package(self, Document, Resources):
        Info = Require_Panel(Document)["template"]
        def _Package(Target):
            Export_Package(Document,Resources,Target)
            if self._Backend=="WB":
                self._Root.Download(str(Target),Target.name)
            self._Log("Exported "+str(Target))
        self._Location("Export template","Export",Info["class"]+"-"+Info["version"]+".gxt","package_folder",_Package,True)

    def _Review_Template(self, Document):
        from Lib.L_Source import _Sources
        Info = Require_Panel(Document)["template"]
        Lines = []
        if self._Node.get("template",{}).get("class")==Info["class"]:
            Current = Project_Sources(self._Document)[self._Node["template"]["file"]]["code"]
            New = Project_Sources(Document)[Info["file"]]["code"]
            Lines.extend(difflib.unified_diff(Current.splitlines(),New.splitlines(),"Selected class","Incoming class",lineterm=""))
            Old = History(self._Document).Branch(self._Page,[self._Node["id"]])
            def _Rows(Nodes):
                return [Item["name"]+" "+str(Item["props"]) for Item in Nodes]
            Lines.extend(difflib.unified_diff(_Rows(Old),_Rows(Document["screens"][0]["nodes"]),"Selected layout","Incoming layout",lineterm=""))
        for Name,Code in _Sources(Document).items():
            Lines.extend(["",Name,*Code.splitlines()])
        self._Review("Template review    •    "+Info["class"],Lines)

    def _Confirm_Update(self, Key):
        self._Menu("Replace selected template?",[
            ("Review changes","Compare class and layout before updating",lambda:self._Review_Template(self._Template_Source(Key)[0])),
            ("Replace selected copy","Replace local children and class. Undo restores them.",lambda:self._Insert((Key,False,"replace"))),
            ("Cancel","Keep current design",lambda:None)],"","Review")

