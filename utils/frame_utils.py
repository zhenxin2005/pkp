
# DEPRECATED: This module references legacy data structures (hands/cards/matches)
# and is not currently used by the main application flow.
# TODO: Update to match current NumberRecognizer/NumberProcessor data model.

import cv2
import numpy as np


def draw_detections(frame, hands=None, cards=None, matches=None):
    frame_copy = frame.copy()
    
    if hands:
        for hand in hands:
            x, y, w, h = hand['bbox']
            cv2.rectangle(frame_copy, (x, y), (x+w, y+h), (0, 255, 0), 3)
            cv2.putText(frame_copy, f"H{hand['id']}", (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    
    if cards:
        for card in cards:
            x1, y1, x2, y2 = card['bbox']
            color = (0, 0, 255) if '红' in card['card'] or '方' in card['card'] else (0, 0, 0)
            cv2.rectangle(frame_copy, (int(x1), int(y1)), (int(x2), int(y2)), color, 3)
            cv2.putText(frame_copy, card['card'], (int(x1), int(y1)-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    
    if matches:
        for match in matches:
            hand = next((h for h in hands if h['id'] == match['hand_id']), None)
            card = next((c for c in cards if c['card'] == match['card']), None)
            if hand and card:
                hx, hy, hw, hh = hand['bbox']
                cx1, cy1, cx2, cy2 = card['bbox']
                h_center = (hx + hw//2, hy + hh//2)
                c_center = ((cx1+cx2)//2, (cy1+cy2)//2)
                cv2.line(frame_copy, (int(h_center[0]), int(h_center[1])),
                         (int(c_center[0]), int(c_center[1])), (255, 0, 0), 2)
    
    return frame_copy
