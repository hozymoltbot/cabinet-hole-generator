#!/usr/bin/env python3
"""
櫃體孔位生成器 (Cabinet Hole Generator)
主程式 - 命令列介面

用法範例:
    python main.py --length 565 --width 530 --thickness 17.5
    python main.py -l 565 -w 530 -t 17.5 --front-edge 32 --back-edge 32
    python main.py -l 565 -w 530 -t 17.5 --groove --groove-depth 5.4
"""

import argparse
import os
from datetime import datetime

from mpr_generator import (
    Panel, 
    SystemHoleConfig, 
    EdgeHoleConfig, 
    HoleConfig,
    GrooveConfig,
    create_panel_with_system_holes
)
from visualizer import visualize_panel, visualize_and_save


def parse_args():
    parser = argparse.ArgumentParser(
        description='櫃體孔位生成器 - 生成 CNC 加工用的 .mpr 檔案',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  基本用法:
    python main.py -l 565 -w 530 -t 17.5
    
  自訂前後緣距離:
    python main.py -l 565 -w 530 -t 17.5 --front-edge 64 --back-edge 64
    
  包含中間孔:
    python main.py -l 565 -w 530 -t 17.5 --include-middle
    
  加入開槽:
    python main.py -l 565 -w 530 -t 17.5 --groove --groove-width 5.8 --groove-depth 5.4
        """
    )
    
    # 板材尺寸
    parser.add_argument('-l', '--length', type=float, required=True,
                        help='板材長度 (mm)')
    parser.add_argument('-w', '--width', type=float, required=True,
                        help='板材寬度 (mm)')
    parser.add_argument('-t', '--thickness', type=float, required=True,
                        help='板材厚度 (mm)')
    
    # 系統孔設定
    parser.add_argument('--spacing', type=float, default=32.0,
                        help='系統孔間距 (預設: 32mm)')
    parser.add_argument('--diameter', type=float, default=8.0,
                        help='系統孔直徑 (預設: 8mm)')
    parser.add_argument('--depth', type=float, default=14.0,
                        help='系統孔深度 (預設: 14mm)')
    
    # 前緣設定
    parser.add_argument('--front-edge', type=float, default=32.0,
                        help='前緣離邊距離 (預設: 32mm)')
    parser.add_argument('--front-hole1-diameter', type=float, default=8.0,
                        help='前緣第一孔直徑 (預設: 8mm)')
    parser.add_argument('--front-hole1-depth', type=float, default=18.0,
                        help='前緣第一孔深度 (預設: 18mm)')
    parser.add_argument('--front-hole2', action='store_true',
                        help='是否有前緣第二孔')
    parser.add_argument('--front-hole2-diameter', type=float, default=8.0,
                        help='前緣第二孔直徑 (預設: 8mm)')
    parser.add_argument('--front-hole2-depth', type=float, default=24.0,
                        help='前緣第二孔深度 (預設: 24mm)')
    
    # 後緣設定
    parser.add_argument('--back-edge', type=float, default=32.0,
                        help='後緣離邊距離 (預設: 32mm)')
    parser.add_argument('--back-hole1-diameter', type=float, default=8.0,
                        help='後緣第一孔直徑 (預設: 8mm)')
    parser.add_argument('--back-hole1-depth', type=float, default=18.0,
                        help='後緣第一孔深度 (預設: 18mm)')
    parser.add_argument('--back-hole2', action='store_true',
                        help='是否有後緣第二孔')
    parser.add_argument('--back-hole2-diameter', type=float, default=8.0,
                        help='後緣第二孔直徑 (預設: 8mm)')
    parser.add_argument('--back-hole2-depth', type=float, default=24.0,
                        help='後緣第二孔深度 (預設: 24mm)')
    
    # 中間孔
    parser.add_argument('--include-middle', action='store_true',
                        help='是否包含中間系統孔')
    
    # 開槽設定
    parser.add_argument('--groove', action='store_true',
                        help='是否開槽')
    parser.add_argument('--groove-width', type=float, default=5.8,
                        help='槽寬 (預設: 5.8mm)')
    parser.add_argument('--groove-depth', type=float, default=5.4,
                        help='槽深 (預設: 5.4mm)')
    parser.add_argument('--groove-distance', type=float, default=19.5,
                        help='開槽離邊距離 (預設: 19.5mm)')
    parser.add_argument('--groove-side', type=str, default='back',
                        choices=['back', 'left', 'right', 'front'],
                        help='開槽位置 (預設: back)')
    
    # 輸出設定
    parser.add_argument('-o', '--output-dir', type=str, default='.',
                        help='輸出目錄 (預設: 當前目錄)')
    parser.add_argument('-n', '--name', type=str, default='',
                        help='板材名稱')
    parser.add_argument('-p', '--part-number', type=str, default='',
                        help='料號')
    parser.add_argument('--no-preview', action='store_true',
                        help='不顯示預覽圖')
    parser.add_argument('--save-image', action='store_true',
                        help='儲存預覽圖片')
    
    return parser.parse_args()


def main():
    args = parse_args()
    
    # 建立輸出目錄
    os.makedirs(args.output_dir, exist_ok=True)
    
    # 設定前緣孔位
    front_hole1 = HoleConfig(
        diameter=args.front_hole1_diameter,
        depth=args.front_hole1_depth
    )
    front_hole2 = None
    if args.front_hole2:
        front_hole2 = HoleConfig(
            diameter=args.front_hole2_diameter,
            depth=args.front_hole2_depth
        )
    
    front_edge = EdgeHoleConfig(
        distance_from_edge=args.front_edge,
        hole1=front_hole1,
        hole2=front_hole2
    )
    
    # 設定後緣孔位
    back_hole1 = HoleConfig(
        diameter=args.back_hole1_diameter,
        depth=args.back_hole1_depth
    )
    back_hole2 = None
    if args.back_hole2:
        back_hole2 = HoleConfig(
            diameter=args.back_hole2_diameter,
            depth=args.back_hole2_depth
        )
    
    back_edge = EdgeHoleConfig(
        distance_from_edge=args.back_edge,
        hole1=back_hole1,
        hole2=back_hole2
    )
    
    # 系統孔設定
    hole_config = SystemHoleConfig(
        spacing=args.spacing,
        diameter=args.diameter,
        depth=args.depth,
        front_edge=front_edge,
        back_edge=back_edge,
        include_middle=args.include_middle
    )
    
    # 開槽設定
    groove_config = None
    if args.groove:
        groove_config = GrooveConfig(
            enabled=True,
            width=args.groove_width,
            depth=args.groove_depth,
            distance_from_edge=args.groove_distance,
            side=args.groove_side
        )
    
    # 建立板材
    panel = create_panel_with_system_holes(
        length=args.length,
        width=args.width,
        thickness=args.thickness,
        hole_config=hole_config,
        groove_config=groove_config,
        name=args.name,
        part_number=args.part_number
    )
    
    # 生成檔名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{args.length:.0f}x{args.width:.0f}x{args.thickness:.1f}"
    
    # 儲存 MPR 檔案
    mpr_path = panel.save(args.output_dir, filename)
    print(f"✅ MPR 檔案已儲存: {mpr_path}")
    
    # 統計
    print(f"\n📊 統計:")
    print(f"   板材尺寸: {args.length} x {args.width} x {args.thickness} mm")
    print(f"   垂直孔數: {len(panel.vertical_holes)}")
    print(f"   水平孔數: {len(panel.horizontal_holes)}")
    print(f"   開槽數量: {len(panel.grooves)}")
    
    # 儲存圖片
    if args.save_image:
        img_path = visualize_and_save(panel, args.output_dir, filename)
        print(f"🖼️  預覽圖已儲存: {img_path}")
    
    # 顯示預覽
    if not args.no_preview:
        print("\n🔍 顯示預覽圖...")
        visualize_panel(panel, show=True)


if __name__ == '__main__':
    main()
