"""The lemon leaf: outline and veins, registered beside the flora shapes so paint and mesh agree."""
import species as SP
from species import Shape, midrib, pinnate
L = Shape(0.27, [(0, .09), (.08, .34), (.22, .78), (.42, 1), (.62, .93), (.8, .62), (.92, .3), (1, .015)], teeth=(26, .018),
          bites=[(1, .55, .07, .4), (-1, .35, .05, .3)])
L.veins = [midrib(0.016, 0.004)] + pinnate(L.halfw, 8, 0.05, 0.82, 0.16, 0.9, 0.005)
SP.SHAPES['lemon'] = L
SP.ATLAS['lemon'] = SP.leaf_cells()
