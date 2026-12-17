# Gluonix screen 1

class Details:
    ID = '2915967fa1de5934ab2c20e621c8ff64'
    Properties = {'Width': 520, 'Height': 388, 'Background': '#F2F9F7'}

    def Design(self, UI):
        self.Details_Step = UI.Label(
            ID='f94be0a786c65d3592027978d24e3f53',
            Left=42,
            Top=56,
            Width=400,
            Height=24,
            Mode='Place',
            Value='STEP  2  /  2',
            Foreground='#087863',
            Font_Size=11,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Details_Title = UI.Label(
            ID='b5b3d650a1a45fccb2d962f3790c4656',
            Left=42,
            Top=93,
            Width=440,
            Height=55,
            Mode='Place',
            Value="You're here!",
            Foreground='#182442',
            Font_Size=25,
            Font_Family='Segoe UI',
            Align='left',
            Font_Weight='bold',
        )
        self.Details_Description = UI.Label(
            ID='84ac2458909f503293001cb35836e4c4',
            Left=42,
            Top=158,
            Width=450,
            Height=44,
            Mode='Place',
            Value='Use Back to home to return to the first screen.',
            Foreground='#182442',
            Font_Size=11,
            Font_Family='Segoe UI',
            Align='left',
        )
        self.Back_Button = UI.Button(
            ID='fc8b4242cff654f887edd61a4e8e36d7',
            Left=42,
            Top=256,
            Width=182,
            Height=48,
            Mode='Place',
            Value='Back to home',
            Foreground='#FFFFFF',
            Font_Size=11,
            Font_Family='Segoe UI',
            Background='#087863',
            Border_Radius=7,
            Events={'On_Click': 'Go_Back'},
        )

# --- Custom Python ---
