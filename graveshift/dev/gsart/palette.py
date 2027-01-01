"""Every colour in the pack. Seven tones each, dark to light, shifted in hue by hand so that shadows stay rich."""
from .core import Mat

STEEL = Mat("#16262b #25393e #375457 #50777a #73a098 #9cc6b8 #cdeadb")
GALV = Mat("#1d1f26 #30343d #4a505a #6b737b #8f979b #b6bcba #dfe2da")      # bare metal
VERMIL = Mat("#35101a #64171f #992722 #cf3b2a #ec6340 #f9936180 #ffd2a6".replace("80 ", " "))
CREAM = Mat("#5d4632 #8a6b4a #b8976a #dcc08c #f2dcae #fdefcb #fffbec")
BRASS = Mat("#37200f #653a12 #9f6119 #d38e27 #f1b23c #fbd470 #fff6c8")
WOOD = Mat("#1c110e #331d12 #523019 #744624 #966334 #b9854a #dcae72")
INK = Mat("#08070c #12101a #1d1a28 #2a2638 #3b364b #524c63 #70697f")
TILE = Mat("#4a3a33 #6f5a4b #96806a #baa68a #d6c6a6 #ebe0c4 #f9f3e0")
TEAL = Mat("#0c2427 #143b3d #1f5a57 #2f7f76 #4da696 #82ccb6 #c4efdb")
NIGHT = Mat("#070a16 #0d1326 #16203b #213157 #344a78 #5571a0 #8aa8cc")
VIOLET = Mat("#170b22 #2a1440 #472269 #6b3a9c #8a4fd0 #b98af0 #e6c8ff")
LEAF = Mat("#10201a #1c3625 #2b5232 #41733f #61964c #8dbb61 #c3de8c")
PAPER = Mat("#4b443f #77706a #a19a8e #c4bdab #ddd7c3 #eee9d8 #fbf8ee")
NEWS = Mat("#3b3a3c #66635f #928d83 #b5af9f #cfc9b6 #e2ddca #f1eddd")
RUST = Mat("#21100c #3d1d12 #63301a #8c4a22 #ae682f #cb8a4a #e6b27c")
RUBBER = Mat("#0a0b0d #14161a #1f2228 #2c3038 #3c414a #50565f #6c7279")
FLESH = Mat("#3b2428 #5f3a3a #8a5a52 #b98072 #dba894 #f0cab4 #fce8d8")      # the thing in the head: pale, a little grey
WALLP = Mat("#170709 #2e0d12 #4d161d #7d1f2b #a13238 #c75850 #eb9478")      # wallpaper red
GINGER = Mat("#3b1c12 #6a3216 #9c4e1c #d07a2c #ec9f4a #f9c682 #fff0cf")
LAMP = Mat("#5b2a0c #9a4f12 #d98424 #ffb43e #ffd06a #ffe7a3 #fffbe2")

# one glow per meaning (alpha under 255 glows)
G = {
    "amber": "#ffcf6a28", "amber_hot": "#fff4cc10", "amber_dim": "#e0923c60",
    "warm": "#ffe9b830", "verm": "#ff6a3c30", "verm_hot": "#ffc9a018", "teal": "#7fe0cc30",
    "violet": "#b174f030", "violet_hot": "#f0dcff18", "white": "#ffffff10", "blue": "#8fd4ff30",
    "gold": "#ffd24a20", "green": "#9be36a30", "red": "#ff3b3030",
}
