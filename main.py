import os, threading, time
from google import genai
from google.genai import types
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.image import Image as KivyImage
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle

Window.softinput_mode = "below_target"
Window.clearcolor = (0.05,0.05,0.05,1)
models = ["gemini-4-hydrogen","gemini-3.8-flash","gemini-3.5-flash-lite"]

class Bubble(BoxLayout):
    def __init__(self, text, is_user=False, **kwargs):
        super().__init__(size_hint_y=None, padding=5, **kwargs)
        self.bind(minimum_height=self.setter("height"))
        label = Label(text=text, size_hint_y=None, halign="left", valign="top",
                      color=(1,1,1,1), text_size=(Window.width*0.65,None), padding=(12,10))
        label.bind(texture_size=label.setter("size"))
        with label.canvas.before:
            Color(0,0,0,1) if is_user else Color(0.18,0.18,0.18,1)
            self.bg = RoundedRectangle(radius=[15], pos=label.pos, size=label.size)
        label.bind(pos=lambda i,v: setattr(self.bg,"pos",v), size=lambda i,v: setattr(self.bg,"size",v))
        if is_user:
            self.add_widget(Label(size_hint_x=0.3)); self.add_widget(label)
        else:
            self.add_widget(label); self.add_widget(Label(size_hint_x=0.3))

class WebtechAI(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(orientation="vertical", padding=10, spacing=10, **kwargs)
        self.app = app
        self.history = []
        self.key_path = os.path.join(app.user_data_dir, "key.txt")
        self.api_key = open(self.key_path).read().strip() if os.path.exists(self.key_path) else ""
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None

        self.add_widget(Label(text="Webtech AI", font_size=28, size_hint_y=None, height=50, bold=True, color=(1,1,1,1)))
        top = BoxLayout(size_hint_y=None, height=60, spacing=8)
        self.input_box = TextInput(hint_text="Type message here...", multiline=False, font_size=18,
            padding=[10,15,10,10], background_color=(0.15,0.15,0.15,1),
            foreground_color=(1,1,1,1), hint_text_color=(0.7,0.7,0.7,1), cursor_color=(1,1,1,1))
        self.input_box.bind(on_text_validate=self.send_message)
        del_btn = Button(text="Del", size_hint_x=None, width=70, background_color=(0,0,0,1))
        del_btn.bind(on_press=lambda x: setattr(self.input_box,"text",self.input_box.text[:-1]))
        clear_btn = Button(text="Clear", size_hint_x=None, width=80, background_color=(0.25,0.25,0.25,1))
        clear_btn.bind(on_press=lambda x: setattr(self.input_box,"text",""))
        send_btn = Button(text="Send", size_hint_x=None, width=90, background_color=(0,0,0,1))
        send_btn.bind(on_press=self.send_message)
        top.add_widget(self.input_box); top.add_widget(del_btn); top.add_widget(clear_btn); top.add_widget(send_btn)
        self.add_widget(top)

        self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8, padding=5)
        self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
        self.scroll = ScrollView(size_hint_y=1); self.scroll.add_widget(self.chat_box); self.add_widget(self.scroll)

        if self.api_key:
            self.add_bubble("Webtech AI: Hello! I can chat and draw.\nType: draw a cat wearing sunglasses", False)
        else:
            self.add_bubble("Webtech AI: Welcome! First paste your Gemini API key (starts with AIza) and press Send. I will save it.", False)

    def add_bubble(self, text, is_user=False):
        Clock.schedule_once(lambda dt: (self.chat_box.add_widget(Bubble(text,is_user)),
            Clock.schedule_once(lambda d: setattr(self.scroll,"scroll_y",0),0.1)))
    def add_image(self, path):
        Clock.schedule_once(lambda dt: self.chat_box.add_widget(KivyImage(source=path,size_hint_y=None,height=320,allow_stretch=True)))
    def send_message(self, instance):
        user_text = self.input_box.text.strip()
        if not user_text: return
        self.input_box.text = ""
        if not self.api_key:
            self.api_key = user_text
            open(self.key_path,"w").write(self.api_key)
            self.client = genai.Client(api_key=self.api_key)
            self.add_bubble("Key saved! Now chat normally, or type: draw a cat", False)
            return
        self.add_bubble(user_text, True)
        threading.Thread(target=self.get_reply, args=(user_text,), daemon=True).start()
    def get_reply(self, user_text):
        if user_text.lower().startswith("draw "):
            prompt = user_text[5:].strip()
            self.add_bubble(f"Drawing '{prompt}'... wait small", False)
            for attempt in range(3):
                try:
                    r = self.client.models.generate_content(model="gemini-3.1-flash-image", contents=prompt,
                        config=types.GenerateContentConfig(response_modalities=["IMAGE"]))
                    for part in r.candidates[0].content.parts:
                        if part.inline_data is not None:
                            path = os.path.join(self.app.user_data_dir,"webtech_image.png")
                            open(path,"wb").write(part.inline_data.data)
                            self.add_bubble("Done! Here is your picture:", False); self.add_image(path); return
                except Exception: time.sleep(3)
            self.add_bubble("Drawing failed, check internet and try again.", False); return
        self.history.append({"role":"user","parts":[{"text":user_text}]})
        for attempt in range(2):
            for model in models:
                try:
                    r = self.client.models.generate_content(model=model, contents=self.history)
                    self.history.append({"role":"model","parts":[{"text":r.text}]})
                    self.add_bubble(r.text, False); return
                except Exception: continue
            time.sleep(3)
        self.add_bubble("No connection. Check data/WiFi and send again.", False)

class WebtechApp(App):
    def build(self): return WebtechAI(self)

if __name__ == "__main__":
    WebtechApp().run()
