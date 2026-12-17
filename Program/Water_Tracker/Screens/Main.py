# Gluonix screen 1

class Main:
    ID = 'f9d3a6a985ec5d8585f1a804406136b3'
    Properties = {'Width': 520, 'Height': 388, 'Background': '#FFFFFF'}

    def Design(self, UI):
        self.Kicker = UI.Label(
            ID='a4d18c87fd135551a753434a5adf2834',
            Left=42,
            Top=32,
            Width=220,
            Height=24,
            Mode='Place',
            Value='DAILY GOAL',
            Foreground='#5146DE',
            Font_Size=10,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Title = UI.Label(
            ID='160ec5dc14c25b0cafca0e9f82475b6a',
            Left=42,
            Top=65,
            Width=430,
            Height=50,
            Mode='Place',
            Value='Water tracker',
            Foreground='#182442',
            Font_Size=25,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Hint = UI.Label(
            ID='b182577449875394af4e1c44e48dd7b5',
            Left=43,
            Top=119,
            Width=430,
            Height=28,
            Mode='Place',
            Value='Keep track of your daily water intake.',
            Foreground='#66728A',
            Font_Size=12,
            Font_Family='Segoe UI',
            Align='left',
        )
        self.Summary = UI.Frame(
            ID='185e8a99e91d5f9f8959f78d2197a595',
            Left=44,
            Top=169,
            Width=432,
            Height=100,
            Mode='Place',
            Background='#F1F3FF',
            Border_Size=0,
            Border_Color='#C9D2E2',
            Border_Radius=12,
        )
        self.Summary.Count = UI.Label(
            ID='82219bf28d2d5ec6b8d116e62728377e',
            Left=20,
            Top=12,
            Width=220,
            Height=38,
            Mode='Place',
            Value='3 of 8 glasses',
            Foreground='#182442',
            Font_Size=14,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Summary.Percent = UI.Label(
            ID='a6f562b9d4a95df5a3030fc62e8c859b',
            Left=316,
            Top=12,
            Width=96,
            Height=38,
            Mode='Place',
            Value='38%',
            Foreground='#5146DE',
            Font_Size=11,
            Font_Family='Segoe UI',
            Align='right',
            Font_Weight='bold',
        )
        self.Summary.Meter = UI.Bar(
            ID='2d029b7cda7e523495551700dd8e71c9',
            Left=20,
            Top=62,
            Width=392,
            Height=10,
            Mode='Place',
            Progress=37.5,
            Background='#D9DDF6',
            Foreground='#5146DE',
            Border_Radius=5,
        )
        self.Add = UI.Button(
            ID='db073a5b2b765a55849492684798be54',
            Left=44,
            Top=298,
            Width=298,
            Height=48,
            Mode='Place',
            Value='+   Add a glass',
            Foreground='#FFFFFF',
            Font_Size=11,
            Font_Family='Segoe UI',
            Background='#5146DE',
            Border_Radius=7,
            Font_Weight='bold',
            Events={'On_Click': 'Add_Glass'},
        )
        self.Reset = UI.Button(
            ID='b51440761da05d50accf291bb8a36830',
            Left=356,
            Top=298,
            Width=120,
            Height=48,
            Mode='Place',
            Value='Reset',
            Foreground='#182442',
            Font_Size=11,
            Font_Family='Segoe UI',
            Background='#EEF0F6',
            Border_Radius=7,
            Events={'On_Click': 'Reset_Goal'},
        )

# --- Custom Python ---
