# Designer | Get started | Try the Python examples
Open **Studio +** and choose **Welcome and templates**. Open **Examples** and pick one of the examples below, then save it under a new name. Each template creates an editable project with a Main.py and a Screens folder. Photo Studio also has an Assets folder.

In **Settings** → **Run & Debug**, choose **Native** or **Web app** and save. Press **Play** on the top bar. To change the example, stop the preview, adjust a widget or open the Python editor, then press **Play** again.

## Fieldwork

Explore an eight-screen maintenance app with 165,250 simulated SQLite records. Open **Work orders**, select a row and update its status. In **Inventory**, enter a stock adjustment with a reason and find the entry in **Activity**. **Reports** saves monthly totals as CSV.

Allow a moment on the first run to create the database. Changes persist between launches on the same host. Set `FIELDWORK_DATA` to a separate folder before launching to try another dataset. Use a 1200 × 768 desktop viewport or larger.

## Touch_Desk

![Touch Desk with a shared keyboard and number pad](../Images/Touch_Desk.png)

Tap Customer and type a name with the full keyboard. Tap Phone and use the number pad. Choose **Check** to validate the name and phone. Try adding a tag, changing the service or selecting a different typeface for the notes. The example keeps the form in memory. See [forms and navigation](06_Inputs.md) and [on-screen keyboards](06_Keyboard.md).

## Event_Card

![Event card with a live invitation preview](../Images/Event_Card.png)

Type an event name, choose a day and time and select a card color. The preview updates as you edit. Clear the time to see how the code handles an empty value. In Main.py, read the Update handler to see how [picker fields](06_Pickers.md), text and contrasting colors work together.

## Photo_Studio

![Photo Studio with a sample image and its editing tools](../Images/Photo_Studio.png)

Try Rotate right, Flip horizontally and Black and white. Brighten can be applied more than once. Reset restores the last image you opened. **Save PNG** creates a numbered copy in a folder you choose on the desktop. In a browser it downloads a copy. The original is unchanged.

## Video_Player

![Motion video player with a built-in loop](../Images/Video_Player.png)

Press **Play** to start the built-in ten-second animation. Press the picture to pause, click or drag the progress bar to seek, or choose **Restart**. Open video loads a local clip. Try a small H.264 MP4 if your OpenCV installation supports it. This example displays silent video only.

Web file selection transfers a copy to the application host. Use small files you are comfortable sharing with that host. Both media examples work locally with the supplied Python dependencies.

## Run a template directly

From the Gluonix source directory, use either command below. Replace the folder name to try a different example.

```text
python -B Program/Photo_Studio/Main.py --base TK
python -B Program/Photo_Studio/Main.py --base WB
```
