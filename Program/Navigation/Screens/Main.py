# Gluonix screen 1

class Main:
    ID = 'f9d3a6a985ec5d8585f1a804406136b3'
    Properties = {'Width': 520, 'Height': 388, 'Background': '#F5F6FC'}

    def Design(self, UI):
        self.Main_Step = UI.Label(
            ID='9fa3ab7daa2156cc894dc9fa03bcc56c',
            Left=42,
            Top=56,
            Width=400,
            Height=24,
            Mode='Place',
            Value='STEP  1  /  2',
            Foreground='#5146DE',
            Font_Size=11,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Main_Title = UI.Label(
            ID='81a053cffa495286914b85f45735b88d',
            Left=42,
            Top=93,
            Width=440,
            Height=55,
            Mode='Place',
            Value='Welcome',
            Foreground='#182442',
            Font_Size=25,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Main_Description = UI.Label(
            ID='dd06894061f954a1af0191a1301736cb',
            Left=42,
            Top=158,
            Width=450,
            Height=44,
            Mode='Place',
            Value='Select Continue to visit the Details screen.',
            Foreground='#182442',
            Font_Size=11,
            Font_Family='Segoe UI',
            Align='left',
        )
        self.Continue_Button = UI.Button(
            ID='30620b8ceaed55e7aa48fa0ef85f670b',
            Left=42,
            Top=256,
            Width=182,
            Height=48,
            Mode='Place',
            Value='Continue',
            Foreground='#FFFFFF',
            Font_Size=11,
            Font_Family='Segoe UI',
            Background='#5146DE',
            Border_Radius=7,
            Events={'On_Click': 'Go_Next'},
        )

# --- Custom Python ---
