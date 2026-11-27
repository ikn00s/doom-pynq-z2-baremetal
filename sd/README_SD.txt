CONTENTS OF THE microSD CARD (FAT32)
====================================

Stages 2, 3 and 4 (JTAG boot from the SDK):
    DOOM1.WAD            <- required, in the ROOT

Stage 5 (stand-alone boot):
    BOOT.bin             <- generated with "Create Boot Image"
    DOOM1.WAD

Doom creates these by itself when it runs:
    .default.cfg         configuration
    .savegame\           saved games

Optional:
    doomargs.txt         extra Doom arguments, e.g.:  -skill 4 -warp 1 3

IMPORTANT
* The file system must be FAT32 (not exFAT or NTFS).
  Cards larger than 32 GB: see the lab guide, Stage 0 (diskpart or Rufus).
* DOOM1.WAD must be 4,196,020 bytes. If it is about 275 KB, it is a web page, not the game.
