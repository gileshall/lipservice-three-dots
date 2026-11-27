# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""Numbers read off the pictures by hand.

The model paints; it does not say where things are. After each picture was approved, these were
measured from it with a grid laid over, and the film is built on them. They hold for those
pictures only, which is why every repainting is checked against the approved one.
"""
# the room (2048 x 864)
SHOT = (1408, 800)                                # every close shot is repainted at this size
BOX = {"glass": (390, 442, 554), "candle": (1160, 290, 853), "painting": (653, 8, 860), "paper": (880, 500, 580)}   # where each close shot sits in the room: x, y, width
FACES = [(845, 232), (1007, 232), (1171, 232), (1330, 232)]       # soprano, alto, tenor, bass, in the room
EDGES = (1270.0, 1470.0)                          # the table top at twice the room's size: its back edge at the wall, its front edge

# the painting shot
CANVAS = (156, 131, 1108, 500)                    # the canvas inside its frame: x, y, width, height
PORTRAIT = (384, 640)                             # one singer's quarter of the canvas picture

# the glass shot
BOWL = (718, 285, 160, 172)                       # the bowl's lower half: centre x, y, half-width, depth
GLASS_AT = (540, 80, 900, 470)                    # the part of the shot the wine lives in
BRIM = 236                                        # the wine is never above this row

# the paper shot
OLD_SHEET = [(165, 322), (1135, 322), (1330, 585), (135, 585)]    # all that the first, creased sheet covered
NEW_SHEET = [(215, 348), (1085, 348), (1250, 548), (182, 548)]    # the flat sheet laid in its place
QUAD = [(217, 346), (1088, 346), (1236, 546), (174, 546)]         # the flat sheet's corners as painted, from top left round

# the candle shot
CANDLE_AT = (540, 0, 724, 330)                    # the part of the shot the candle lives in
TOP, RIM, CAP = 148, 308, 14                      # the candle's top; the socket's rim; rows of wax that go down with the flame
COLUMN = (594, 664)                               # the candle with its glow
SHAFT = (604, 651)                                # the wax itself
WALL = (585, 671)                                 # the wall is filled across between these columns

# the view from straight above the sheet (1280 x 720)
BORDER_AT = (195, 78, 1095, 642)                  # where the border's canvas lies
