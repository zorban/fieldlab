# Spec Delta

## ADDED Requirements

### Requirement: Arrowheads in 3D
In a 3D view, every arrowhead SHALL stay readable from any camera angle. This covers field vectors,
forces and their components, field-line arrowheads and the axes' arrowheads. Seen from any
direction, the width of a head across the arrow SHALL be at least 70% of its width when seen
face-on. This SHALL hold for the starting camera, for a video that moves the camera and for a
camera turned in the window. A head's length, colour and opacity SHALL be the same as without this
rule. In a cross-section, arrowheads SHALL be drawn as before.

#### Scenario: Head seen from the side
- **WHEN** book problem 9 is drawn in 3D with `view.field_vectors(at=[M])`
- **THEN** the arrowhead at `M`, projected with the view's starting camera, is at least 70% as wide
  as it is when seen face-on

#### Scenario: Any camera angle
- **WHEN** an arrow in a 3D view points along `(1, 1, 0)` and its head is projected along each of a
  set of directions spread over the sphere
- **THEN** in every direction the projected width of the head across the arrow is at least 70% of
  its face-on width

#### Scenario: Every kind of arrowhead
- **WHEN** a 3D view has field vectors, forces with components, field lines and axes
- **THEN** every arrowhead of each of them meets the 70% rule

#### Scenario: Cross-sections unchanged
- **WHEN** a cross-section is drawn with field vectors, field lines and equipotentials
- **THEN** its picture is the same as before this change (the cross-section case of the Cairo
  baseline is unchanged)
