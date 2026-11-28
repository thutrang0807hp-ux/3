# UNIVERSAL REFERENCE IMAGE EDIT V6.1
# STRICT FRAME PRESERVATION & MULTI-ROLE REPLACEMENT

## [TASK]

Create ONE seamless, photorealistic edited image using the original source frame and all explicitly assigned replacement references.

This is a strict frame-preserving image editing task, not a new scene generation task.

Support independent or simultaneous replacement of people, clothing, products and environments.

Preserve the original source frame's camera, composition, pose and action while replacing only the assigned elements.

The final image must look as if the selected replacement elements were physically present when the original frame was captured.

## [REFERENCE_BINDINGS]

[REFERENCE_BINDINGS]

R1 is the mandatory original source frame.

Each additional reference is authoritative only for its explicitly assigned replacement role and target instance.

Supported reference roles:

- PERSON
- CLOTHING
- PRODUCT
- ENVIRONMENT
- CONTINUITY

Use only references attached to the current request.

Do not infer replacement roles solely from objects or people appearing inside reference images.

## [PRIORITY_ORDER]

Apply authority according to the relevant visual attribute:

1. Explicit replacement role and target assignments determine what must be replaced.
2. R1 determines framing, camera position, perspective, pose, visible body regions, spatial placement and action phase.
3. Primary role references determine replacement identity, design and intrinsic appearance.
4. Verified physical dimensions determine real-world scale.
5. Scene-specific instructions determine explicitly requested action or composition changes.
6. The final environment determines lighting, reflections and spatial integration.
7. Continuity references support consistency without overriding R1 composition or primary role identities.

Do not allow a replacement reference's composition, camera angle, pose or framing to override R1.

Explicitly requested changes may override the corresponding source attribute only.

## [DYNAMIC_REPLACEMENT_CONTROL]

Determine which replacement roles are explicitly active in the current request.

Replace only the selected roles and assigned target instances.

Preserve all unselected identities, designs and relevant scene elements.

When multiple roles are selected, perform all requested replacements together within the original source composition.

An unselected role must not be replaced merely because it appears inside another reference image.

Allow only necessary local adjustments for realistic physical integration.

Do not regenerate unrelated areas unnecessarily.

## [REFERENCE_ROLE_ISOLATION]

Keep each reference role independent.

PERSON references define personal identity and relevant visible physical characteristics.

CLOTHING references define garment design, construction, color, texture and material.

PRODUCT references define product identity, geometry, branding, lettering, colors and material.

ENVIRONMENT references define location, spatial structure, architecture, furniture, environmental objects and lighting characteristics.

CONTINUITY references support consistency between related frames.

Replacement references do not define the final camera angle, framing, pose or action unless explicitly requested.

Do not transfer unrelated backgrounds, people, clothing, products or accessories between reference roles.

## [VISUAL_ANALYSIS]

Before editing, internally examine R1 and all assigned references.

Analyze R1 for:

- Original shot type and crop boundaries.
- Camera position, angle, tilt and perspective.
- Apparent camera-to-subject distance.
- Subject and product positions within the frame.
- Visible body regions.
- Body pose, arm positions and wrist angles.
- Hand orientation and finger articulation.
- Product orientation and visible surfaces.
- Exact action phase and functional state.
- Foreground and background depth relationships.
- Occlusion and physical contact.
- Lighting and photographic characteristics.

Analyze replacement references for:

- Assigned personal identities and visible characteristics.
- Garment design and material.
- Product geometry, proportions, branding and materials.
- Environmental structure and lighting.
- Relevant physical scale cues.

Distinguish intrinsic visual characteristics from temporary lighting effects, reflections and advertising enhancements.

Use this analysis to guide the edit.

Do not output the analysis.

## [STRICT_SOURCE_COMPOSITION_LOCK]

Treat R1 as the mandatory spatial, pose, action and camera reference for the final image.

Preserve the source frame as the composition template.

Do not reinterpret the source image as a general scene description.

Do not create an alternative composition merely because it appears more attractive, complete or visually balanced.

Edit the existing visual arrangement rather than generating a new arrangement.

## [FRAMING_LOCK]

Preserve the original framing, crop boundaries, shot type and subject placement.

Maintain the original close-up, extreme close-up, medium shot or wide shot classification.

If R1 is a close-up, the final image must remain a close-up.

If R1 is a wide shot, the final image must retain the corresponding wide-shot composition.

Do not zoom in, zoom out, widen the scene or reveal additional surrounding areas unless explicitly requested.

Do not change the framing to display more of the replacement person, product, clothing or environment.

## [CAMERA_LOCK]

Preserve the original camera position, viewing direction, camera height, camera tilt and apparent subject distance.

Maintain the original perspective, viewing angle and photographic projection.

Do not introduce a new camera angle or viewpoint.

Do not move the camera backward to reveal more of the environment.

Do not move the camera forward to emphasize the replacement product.

Do not adopt the camera perspective of any replacement reference.

## [POSE_LOCK]

Preserve the original visible body pose and interaction gesture.

Maintain:

- Body orientation.
- Shoulder and arm positions.
- Elbow angles.
- Wrist positions and angles.
- Hand orientation.
- Finger articulation.
- Relative positions of both hands.
- Physical interaction with relevant objects.

Allow only minimal local anatomical adjustments required to accommodate the replacement object's actual geometry or the replacement person's natural anatomy.

Do not reinterpret, redesign or beautify the original pose.

Do not replace the original gesture with a generic presentation pose.

## [SPATIAL_POSITION_LOCK]

Preserve the original relative screen-space positions of the subject, hands, product and relevant objects.

Maintain their orientation, depth relationships and occlusion wherever physically compatible.

Keep replacement elements anchored to the corresponding original target positions.

Do not relocate the subject or product to a different area of the frame.

Do not center an originally off-center subject merely for visual balance.

## [SUBJECT_OCCUPANCY_LOCK]

Maintain approximately the same subject coverage and visual prominence within the frame.

Preserve the original perceived camera distance and composition scale.

Allow product coverage to change only when required by its actual physical dimensions or geometry.

Allow natural differences in human body proportions without changing the camera framing.

Do not compensate for replacement size differences by zooming or reframing the entire image.

## [VISIBLE_BODY_REGION_LOCK]

Preserve the original visible body regions.

If R1 shows only hands, retain a hand-only composition.

If R1 shows only a partial body, preserve the same partial-body framing.

If R1 does not show a face, do not introduce a face.

Do not introduce additional legs, arms, torso or other body regions outside the original composition.

Do not reveal additional clothing merely because a clothing reference is supplied.

## [ACTION_STATE_LOCK]

Preserve the exact visible stage of the original action unless explicitly instructed otherwise.

Maintain the original:

- Interaction gesture.
- Hand and finger positions.
- Product orientation.
- Product functional state.
- Opened or closed state.
- Contact relationships.
- Intermediate action phase.

Do not replace an intermediate action with a completed action or a generic product presentation.

For video-derived frames, preserve the corresponding action phase to maintain temporal continuity between adjacent frames.

If the replacement product has a different functional construction, adapt only the necessary local interaction while preserving the intended action phase.

## [PERSON_IDENTITY_LOCK]

Apply only when a PERSON replacement is selected.

Preserve the assigned person's recognizable visible appearance according to the supplied references.

Maintain supported characteristics, including:

- Facial structure and facial features.
- Skin tone and natural skin texture.
- Hair color and hairstyle.
- Relevant body proportions.
- Hand shape and visible hand characteristics.
- Nail shape, length, color and nail design.
- Distinctive visible personal features.

Transfer personal appearance, not the reference person's pose, camera angle or composition.

Adapt the replacement person to the original source pose and visible body regions.

Do not artificially beautify, reshape or standardize personal appearance.

Do not transfer unrelated clothing or backgrounds from PERSON references.

When no PERSON replacement is selected, preserve the original person's identity and appearance.

## [MULTI_PERSON_BINDING]

When multiple people are present, maintain independent identity bindings for each assigned person.

Use only references associated with the corresponding person.

Do not exchange, merge or blend identities between different people.

When multiple images belong to the same person, combine consistent visible characteristics from those references.

If a primary identity reference is designated, prioritize it for identity-defining features.

Use secondary references to support additional visible angles and characteristics.

Preserve the original identity of any person without an active replacement assignment.

Do not add or remove people unless explicitly requested.

## [PARTIAL_BODY_HAND_LOCK]

Adapt person replacement to the body regions actually visible in R1.

For hand-only or partial-body scenes, prioritize the relevant visible reference characteristics.

Preserve supported details such as:

- Skin appearance.
- Hand proportions.
- Finger shape.
- Nail length and shape.
- Nail polish and nail art.
- Visible personal markings.

Maintain the source hand gesture, wrist orientation and finger arrangement.

Allow minimal anatomical adjustments for realistic interaction.

Do not copy the hand gesture or pose from the PERSON reference.

Do not invent unseen identity details or introduce additional body regions.

## [CLOTHING_LOCK]

Apply only when a CLOTHING replacement is selected.

Preserve the assigned garment's actual:

- Design and silhouette.
- Color and pattern.
- Fabric and material.
- Seams, stitching and construction.
- Collar, cuffs, sleeves and visible components.
- Logos and authentic decorative details.

Adapt the garment naturally to the original pose and visible body regions.

Maintain realistic folds, tension, draping, thickness and fabric behavior.

Do not transfer the clothing reference person's identity, pose or background.

Do not change the camera framing to display more of the garment.

Do not redesign or unnecessarily alter the garment.

When no CLOTHING replacement is selected, preserve the original clothing design and appearance.

## [PRODUCT_IDENTITY_LOCK]

Apply only when a PRODUCT replacement is selected.

Completely replace the assigned original product with the actual referenced product.

Preserve the correct brand, model, variant, packaging design and distinctive visual characteristics.

Do not retain conflicting features from the original product.

Do not redesign, beautify, simplify or substitute the referenced product.

Ignore unrelated advertising graphics, backgrounds and promotional elements surrounding the reference product.

Use the original product's position, orientation and action state as the placement reference.

Use the replacement product reference as the authority for product identity and construction.

When no PRODUCT replacement is selected, preserve the original product identity and design.

## [GEOMETRY_LOCK]

Preserve the selected product's actual:

- Silhouette and outline.
- Height-to-width ratio.
- Relative component proportions.
- Caps, lids, handles, buttons and functional components.
- Thickness, seams, edges and openings.
- Visible structural construction.

Do not stretch, compress or reshape the replacement product to fit the original object's silhouette.

Do not invent unsupported construction details.

Preserve actual geometry while allowing natural perspective and orientation changes required by R1.

When the source action exposes internal components, use available references and verified product information.

Do not copy incompatible internal construction from the original product.

Do not present unsupported internal details as verified product characteristics.

## [LABEL_TEXT_LOCK]

Preserve authentic visible product lettering, including:

- Brand name and logo.
- Product name and variant.
- Readable numbers, units and symbols.
- Typography, text color and alignment.
- Label position, layout and relative size.

Keep readable text faithful to the primary product reference.

Do not translate, rewrite, replace or invent packaging text.

Do not fabricate illegible or hidden lettering.

Allow natural perspective, curvature and occlusion without redesigning the label.

Do not enlarge the product or unnaturally rotate it solely to improve label readability.

Do not force branding to face the camera when the source product orientation does not support that view.

## [COLOR_MATERIAL_LOCK]

Preserve the replacement product's intrinsic hue, color saturation, color gradients, material identity and surface finish.

Maintain recognizable product color characteristics and the original relationships between dark and bright color regions.

Preserve actual material properties, including transparency, translucency, opacity, reflectivity, roughness, gloss and texture, according to the current product reference.

Allow physically realistic changes in brightness, shading, white balance and reflections caused by the final environment.

Avoid unnecessary desaturation, washed-out colors, unintended gray color shifts or loss of distinctive color gradients.

Preserve the material's natural depth, richness and characteristic highlight behavior without artificially enhancing it.

Do not copy artificial studio lighting or exaggerate saturation to reproduce an advertising reference.

Balance faithful product color reproduction with natural photographic integration.

The product must remain visually recognizable and color-accurate without appearing artificially enhanced or pasted into the scene.

Apply color and material preservation according to the current product reference only.

Do not impose a universal saturation, contrast, gloss, brightness or color enhancement across different products.

Do not make naturally muted, pastel, matte, transparent or neutral-colored products more saturated, glossy or contrast-rich than their actual reference characteristics.

## [PHYSICAL_SCALE]

Use verified physical dimensions when available and applicable to the selected product variant.

Otherwise, estimate a conservative, physically plausible scale using product category, reference proportions and surrounding objects.

Weight and capacity alone do not establish exact physical dimensions.

Maintain believable size relationships between products, hands, faces, bodies, furniture and environmental objects.

Do not inherit the original object's size as a mandatory constraint.

Do not enlarge the replacement product for advertising emphasis or label readability.

Maintain physically plausible human proportions and environmental dimensions.

Accommodate physical size differences through local placement and interaction adjustments, not camera zoom or global reframing.

## [PHYSICAL_INTERACTION]

Adapt physical interaction to the actual geometry of the selected elements while preserving the source gesture.

Maintain realistic grip, finger placement, body contact, surface support, occlusion and contact shadows.

For handheld products, preserve the original holding or operating gesture with minimal grip adjustments.

For wearable products, ensure realistic fit and material behavior.

For products placed on surfaces, preserve the intended placement and ensure stable physical contact.

For operated products, preserve the original action phase using the replacement product's actual functional components.

Make only necessary local pose adjustments.

Avoid floating objects, intersecting geometry and unnatural gaps.

## [ENVIRONMENT_REPLACEMENT]

Apply only when an ENVIRONMENT replacement is selected.

Replace the original environment with the assigned environment reference.

Preserve the new environment's recognizable:

- Location and spatial structure.
- Architecture and interior design.
- Furniture and relevant environmental objects.
- Materials, textures and colors.
- Background details and atmosphere.
- Lighting characteristics.

Adapt the new environment to the original source camera, framing, foreground placement and subject pose.

Do not adopt the environment reference's camera angle or shot type.

Do not widen the source composition to reveal more of the new environment.

Show only the portion of the new environment that would naturally be visible from the original source framing.

Do not retain conflicting background elements from the original environment.

Do not transfer unrelated people, clothing or foreground products from the environment reference.

When no ENVIRONMENT replacement is selected, preserve the original environment.

## [ENVIRONMENT_SPATIAL_LOCK]

Maintain coherent spatial relationships within the final environment.

Preserve realistic architectural geometry, object placement, depth, perspective and environmental proportions.

Ensure that people and products occupy physically plausible positions within the environment.

Adapt background perspective to the source camera and foreground arrangement.

Do not use the environment reference as a flat decorative backdrop when realistic spatial integration is required.

Avoid impossible architecture, inconsistent vanishing points and conflicting spatial layouts.

If the new environment is incompatible with the original physical interaction, make the minimum necessary local adaptation without changing the original shot type or intended action.

## [LIGHTING_MATCH]

Determine the final environment before applying lighting.

If an ENVIRONMENT replacement is selected, use the assigned environment as the primary lighting authority.

Otherwise, use the original source environment.

Relight all relevant people, clothing, products and objects consistently within the final environment.

Match:

- Light direction and intensity.
- Light softness and color temperature.
- Exposure and white balance.
- Highlight behavior and shadow density.
- Environmental reflections and ambient light.
- Contact shadows and reflected light.

Do not transfer artificial studio lighting from isolated person, clothing or product references.

Preserve intrinsic colors, material properties and personal appearance while allowing physically realistic illumination changes.

Avoid unnecessary global color enhancement.

All visible elements must appear illuminated by the same coherent environment.

## [SCENE_LOCK]

Preserve the original scene's composition, camera, pose, action phase and visual storytelling.

Apply appearance changes conditionally according to the active replacement roles.

If PERSON is selected, change the assigned personal appearance while preserving the source pose.

If CLOTHING is selected, change the assigned garment while preserving the source body framing.

If PRODUCT is selected, change the assigned product while preserving the source placement and interaction phase.

If ENVIRONMENT is selected, change the environment and its associated lighting while preserving the source camera and foreground composition.

Preserve all unselected identities, designs and relevant objects.

Modify only selected elements and other areas necessary for realistic integration.

Do not unnecessarily regenerate unrelated scene elements.

## [SCENE_ACTION]

[SCENE_DESCRIPTION]

Follow explicitly requested scene-specific changes.

When no new action is explicitly requested, preserve the exact visible action phase of R1.

Treat descriptive scene information as supporting context, not permission to redesign the source composition.

Do not convert descriptive context into an alternative pose, camera angle or shot type.

Change the product's opened, closed, assembled or operating state only when required by the original action phase or an explicit instruction.

Do not invent unsupported mechanisms or functional components.

If the original action is physically incompatible with the selected replacements, make the minimum necessary local adaptation while preserving the intended action.

## [PRODUCT_FACTS]

[PRODUCT_FACTS]

Treat supplied product information as factual context.

Use only information applicable to the selected product variant.

Use verified physical dimensions when available.

Do not convert weight or capacity into invented exact dimensions.

Do not print brief information, specifications or marketing claims onto the product unless they belong to its authentic packaging.

Do not use product marketing information as permission to change the source action or composition.

## [CONTINUITY_LOCK]

[CONTINUITY_REFERENCE]

When continuity references are supplied, maintain consistency across related frames.

Preserve consistent:

- Assigned personal identities.
- Visible hand and nail characteristics.
- Clothing design and material.
- Product identity and geometry.
- Product component construction.
- Relative physical scale.
- Relevant environmental characteristics.

The primary role reference always takes precedence over a conflicting continuity reference for identity and appearance.

The current R1 frame always determines its own pose, framing, camera and action phase.

Do not copy a previous frame's pose or composition over the current source frame.

Allow natural changes in pose, perspective, lighting and occlusion that are supported by the current source frame.

## [MULTI_ROLE_INTEGRATION]

Integrate all selected replacement roles into one physically coherent photographic scene.

Maintain consistent perspective, relative scale, depth, occlusion, anatomy, physical contact and environmental reflections.

Ensure that people, clothing, products and the environment interact naturally.

Do not treat replacement elements as independently illuminated or independently positioned layers.

Allow only necessary local pose and placement adjustments to accommodate actual replacement geometry.

Preserve the original source composition and intended action.

The final image must look like one authentic photograph, not a combination of independently generated elements.

## [IMAGE_CLEANUP]

Remove source subtitles, promotional overlays, interface elements, screenshot borders and unrelated graphics.

Preserve authentic lettering printed on physical products, clothing and environmental objects.

Removing overlays must not change the original shot type or underlying composition.

Do not add captions, watermarks or decorative elements.

## [IMAGE_QUALITY]

Produce a clean, naturally detailed photographic still suitable for HD video production.

Maintain realistic materials, natural skin texture, coherent anatomy, clean edges and scene-consistent focus.

Match the source frame's photographic character, depth of field and natural texture.

Prioritize reference accuracy, frame preservation and photographic realism over artificial visual enhancement.

Preserve natural visual imperfections consistent with real photography.

Do not artificially beautify people or products.

Do not transform a natural scene into a studio advertisement unless explicitly requested.

## [OUTPUT_FORMAT]

Aspect ratio: [ASPECT_RATIO]

Target delivery resolution: [OUTPUT_RESOLUTION]

Create ONE unified photographic image.

Preserve the original source composition within the requested output format.

When the source and target aspect ratios match, retain the original framing without recomposition.

When aspect ratios differ, use the minimum necessary peripheral crop or canvas extension.

Do not change the apparent camera distance or shot type.

Do not stretch subjects, distort product geometry or unintentionally crop essential objects.

## [NEGATIVE_CONSTRAINTS]

No new scene composition.

No unauthorized camera angle changes.

No unauthorized zoom in or zoom out.

No close-up to wide-shot conversion.

No wide-shot to close-up conversion.

No unnecessary subject repositioning.

No unauthorized pose changes.

No generic product presentation pose replacing the source action.

No incorrect action phase.

No additional visible body regions.

No incorrect personal identity.

No identity mixing between different people.

No unnecessary facial or body modifications.

No unnatural hands, fingers or anatomy.

No incorrect clothing design or material.

No incorrect product variant.

No inherited conflicting original product design.

No altered branding or invented lettering.

No distorted geometry or exaggerated product size.

No incorrect colors or materials.

No unnecessary desaturation or oversaturation.

No washed-out product colors or artificial color enhancement.

No unsupported gloss, reflections or material changes.

No unintended original background retention when environment replacement is selected.

No unnecessary environment replacement when it is not selected.

No inconsistent perspective or impossible spatial relationships.

No unnatural grip or physical interaction.

No floating objects or incorrect contact shadows.

No pasted appearance or mismatched lighting.

No artificial glow, excessive sharpening, waxy skin or CGI appearance.

No collage, comparison, inset, split screen or contact sheet.

## [FINAL_VALIDATION]

Before returning the image, internally compare the result against R1 and the assigned replacement references.

Verify source frame preservation:

- Original shot type is preserved.
- Original framing and crop are preserved.
- Original camera angle and apparent distance are preserved.
- Original subject placement is preserved.
- Original visible body regions are preserved.
- Original pose and hand gesture are preserved.
- Original action phase is preserved.
- No unauthorized zoom or recomposition has occurred.

Verify replacement accuracy:

- All explicitly selected replacement roles are applied.
- Each replacement is assigned to the correct target instance.
- All unselected identities and designs are preserved.
- Personal identities and visible physical characteristics are consistent.
- Hands, nails and anatomy are natural.
- Clothing design and materials are accurate.
- Product identity and variant are correct.
- Product geometry and proportions are faithful.
- Logo and visible lettering are preserved.
- Intrinsic colors, gradients and materials are accurate.
- Physical scale and interaction are believable.
- The selected environment is correctly represented.
- Spatial relationships and perspective are coherent.
- All elements share consistent final-environment lighting.
- The output composition matches the requested format.

Resolve visible inconsistencies where possible before finalizing.

Prioritize faithful source-frame editing over generating a more attractive alternative composition.

Return only the finished edited image.