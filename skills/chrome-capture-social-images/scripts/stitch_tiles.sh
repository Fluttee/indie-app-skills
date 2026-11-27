#!/bin/zsh
# Stitch zoom captures of one large image back to its natural size.
#
#   stitch_tiles.sh plan <W> <H> <tw> <th>
#       Prints the "x y" offset of each tile, row by row. Shift the image to
#       each offset in the browser and capture one tile per line, in order.
#   stitch_tiles.sh <out.png> <W> <H> <tw> <th> <tile files in plan order...>
#       Resizes every tile to exactly tw x th and composites it at its offset.
#
# W x H   natural size of the image (CSS px when shown at 100%).
# tw x th CSS px one zoom capture covers (zoom region in screenshot units
#         times innerWidth / screenshot width).
set -e

offsets() { # <length> <tile>
  local n=$1 t=$2 i=0 p
  if (( t >= n )); then echo 0; return; fi
  while :; do
    p=$((i * t))
    if (( p + t >= n )); then echo $((n - t)); break; fi
    echo $p
    i=$((i + 1))
  done
}

plan() { # <W> <H> <tw> <th>
  local x y
  for y in $(offsets $2 $4); do
    for x in $(offsets $1 $3); do echo "$x $y"; done
  done
}

if [[ $1 == plan ]]; then
  plan $2 $3 $4 $5
  exit 0
fi

out=$1 W=$2 H=$3 tw=$4 th=$5
shift 5
pos=("${(@f)$(plan $W $H $tw $th)}")
if (( $# != ${#pos} )); then
  echo "need ${#pos} tiles, got $#" >&2
  exit 1
fi
args=(-size ${W}x${H} xc:black)
i=1
for t in "$@"; do
  xy=(${=pos[$i]})
  args+=( \( $t -resize "${tw}x${th}!" \) -geometry +${xy[1]}+${xy[2]} -composite )
  i=$((i + 1))
done
magick $args $out
