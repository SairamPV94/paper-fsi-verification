Feel free to push back on any of the comments below.

5.3.1 Turek–Hron FSI2

FSI2 (and maybe FSI*)
"three outer and three pressure correctors per fluid step,", so we don't use residual control?
This is fine - from an accuracy perspective - since FSI convergence is still assured, although I imagine this can change efficiency and robustness, e.g. residual control could be faster or slower. Nothing to change - just a comment to double check.

"Only the material, the inflow and the time step differ." from what? this is not clear to me what they differ with respect to

"and L2 and L3 continued from their checkpoints at t = 11.75 and 12 s,"
A reviewer will wonder where the checkpoints came from - do you mean starting frm an FSI3 initialised solution? If the restart was from the same case with different numerical settings, I am not sure this is relevant or at least we could phrase it more clearly to avoid confusion and to help the readerss understand what we did and why (and why it does not affect results)

"A continuation restores the fields but not the secant information of IQN-ILS,
so it is not bit-identical: two conti ..."
This is related to the previous point: i dont think this is relevant. Given the length of the paper, we are likely looking to shorten it and this content seems not needed and also may cause confusion. We should be transparent but i suspect - at most - this goes in an appendix.

"The run was continued from its checkpoint ..." see above

Between "Convergence" and "Periodicity and window" and "Time step and coupling", it seems that the discussion of the numeric results is excessive - given the page count. I think this - and related discussion - are prime candidates for shortening. We should iedally only note the main tae aways and learning points - we need not comment on everything if not insightful.

"The differences are thus of the size of the reference’s own last level change, and they cannot be attributed to either code."
The last clause here seems strange since the text before this makes a strong case for the difference being down to FeatFlows discretisation error - I would probably just remove "and they cannot be attributed to either code." and let the text speak for itself.

"a tolerance adequate for the displacements inflated it by up to 30% on the uniform family"
Does the uniform family still exist in the paper (was it introduced)? If not, we need to rephrase this. We should take care not to refer to previous version of cases/code that the reviewer has not seen.

Across all the cases, I think the "lessons" learned are important, whereas tedious detailing of all the results add questionable value given the length of the paper. I would consider this when shortening the paper.

5.3.3 Blob in treacle
"not used by Liu et al., and proposed by Liu et al. [70] to" this text is clunky

Another place where space could be saved: the independent references (e.g. Kratos, Fenicx) probably dont need much space -> basically, we just want to show what they converge to and what their convergence is like relative to our solutions where the goal is to provide greater certainty on the values or errors in solutions.It can be useful to note the direction of convergence and related things but comparing mesh-per-mesh does not seem to add value.

